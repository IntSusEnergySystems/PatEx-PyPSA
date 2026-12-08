"""
Post-process correction of the origin of world-market imports into the uncapped
EU-wide pools (oil, coal) of a run solved without ``import_limits.uncapped_pool_tie_break``.

PyPSA-Eur-CANEU's ``split_pooled_supply`` gives each country outside the PatEx region
(CH, GB, NO) its own copy of the pool's world-market import generator, identical to the
EU's (same marginal cost, same ``p_nom``) except for its ``location``. Without an
import cap and without the transit tie-break on the pool flows, the solver is
indifferent between the copies and picks one arbitrarily: e.g. all of Europe's oil
"imported" by CH, which the report then shows as CH's imports and as an inflow into
the EU from CH. Fork ``docs/energy.md``, "Tie-break kept on uncapped pool fuels".

Since the copies are interchangeable, moving dispatch between them changes neither
the objective nor any energy balance (they sit on the same EU-wide bus). This script
moves it to where the tie-break puts it (minimum |net annual pool flow| of each
outside country):

- each outside country's copy supplies its own annual net draw from the pool,
  max(0, -O_c), where O_c is the country's net flow into the pool without its world
  copy (its domestic production, conversion links, minus what its consumers draw);
  hourly profile = the country's hourly net draw, scaled to that annual total;
- the EU's original supplies the rest in every snapshot (total world import unchanged).

Domestic production copies (capped per country) are left as solved. Countries that
produce more than they consume (NO, GB oil) end with no world import and export their
surplus, as in a run with the tie-break; their export to the EU can only decrease, so
the ``export_shares`` limits still hold.

    python scripts/correct_pool_origin.py <pypsa-eur dir> <run> [--horizons 2030 2035 2040]
        [--fuels oil coal] [--dry-run]

The solved network ``solved_<h>.nc`` is kept as ``solved_<h>_before_pool_correction.nc``
and replaced by the corrected one, which records the correction in
``n.meta["pool_origin_correction"]`` (a second call skips it). Run in the PyPSA-Eur pixi
env (needs pypsa and the fork's ``scripts``).
"""

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa

logger = logging.getLogger("correct_pool_origin")

FLAG = "pool_origin_correction"


def correct(n: pypsa.Network, fuels: list[str]) -> pd.DataFrame:
    """Move world-market import dispatch between the copies; returns a report per fuel
    and country (TWh/a before and after)."""
    from scripts._import_limits_config import IMPORT_FUELS, POOL_OF
    from scripts.prepare_sector_network import component_countries, pool_buses

    w = n.snapshot_weightings.generators
    nyears = float(w.sum()) / 8760.0
    gen_ct = component_countries(n, "Generator")
    link_ct = component_countries(n, "Link")
    p = n.generators_t.p
    rows = []
    for fuel in fuels:
        pool = POOL_OF[fuel]
        component, carriers = IMPORT_FUELS[fuel]
        if component != "Generator":
            raise ValueError(f"{fuel}: world-market import is not a generator")
        buses = set(pool_buses(n, pool))
        world = n.generators.index[n.generators.carrier.isin(carriers)
                                   & n.generators.bus.isin(buses)]
        eu = world[gen_ct.reindex(world).isna().values]
        copies = world[gen_ct.reindex(world).notna().values]
        if copies.empty:
            logger.info(f"{fuel}: no world-market copies outside the PatEx region")
            continue
        if len(eu) != 1:
            raise ValueError(f"{fuel}: expected one EU world-market generator, got {list(eu)}")
        eu = eu[0]
        total = p.reindex(columns=world, fill_value=0.0).sum(axis=1)
        new = {}
        for c in sorted(set(gen_ct[copies])):
            mine = copies[gen_ct[copies].eq(c).values]
            # net flow of c into the pool [MW per snapshot], world copies excluded
            gens = n.generators.index[n.generators.bus.isin(buses)
                                      & gen_ct.eq(c).values].difference(mine)
            other = p.reindex(columns=gens, fill_value=0.0).sum(axis=1)
            for col in sorted(x for x in n.links if x.startswith("bus") and x[3:].isdigit()):
                links = n.links.index[n.links[col].isin(buses) & link_ct.eq(c).values]
                if len(links):
                    pk = getattr(n.links_t, f"p{col[3:]}")
                    other -= pk.reindex(columns=links, fill_value=0.0).sum(axis=1)
            draw = (-other).clip(lower=0.0)
            target = max(0.0, -float((other * w).sum()))
            denom = float((draw * w).sum())
            profile = draw * (target / denom) if denom > 0 else draw * 0.0
            before = p.reindex(columns=mine, fill_value=0.0).sum(axis=1)
            # split over c's copies (one per carrier) as the solver did, else evenly
            weights = (p.reindex(columns=mine, fill_value=0.0) * w.values[:, None]).sum()
            weights = weights / weights.sum() if weights.sum() > 0 else \
                pd.Series(1.0 / len(mine), index=mine)
            for g in mine:
                new[g] = profile * weights[g]
            rows.append({
                "fuel": fuel, "country": c,
                "world import before [TWh/a]": float((before * w).sum()) / 1e6 / nyears,
                "world import after [TWh/a]": target / 1e6 / nyears,
                "net pool flow before [TWh/a]":
                    float(((other + before) * w).sum()) / 1e6 / nyears,
                "net pool flow after [TWh/a]":
                    float(((other + profile) * w).sum()) / 1e6 / nyears,
            })
        new = pd.DataFrame(new)
        # where the world import is smaller than the outside countries' draw (coal: the
        # pool is supplied by domestic production; the tie-break cannot buy more world
        # import), the copies share it in proportion and the EU's original gets nothing
        wanted = new.sum(axis=1)
        scale = (total / wanted).where(wanted > total, 1.0).fillna(1.0)
        new = new.mul(scale, axis=0)
        short = int((scale < 1).sum())
        if short:
            logger.info(f"{fuel}: world import below the outside countries' draw in {short} "
                        "snapshots: shared in proportion")
            for r in rows:
                if r["fuel"] == fuel:
                    g_c = [g for g in new if gen_ct[g] == r["country"]]
                    r["world import after [TWh/a]"] = float(
                        (new[g_c].sum(axis=1) * w).sum()) / 1e6 / nyears
                    r["net pool flow after [TWh/a]"] = r["net pool flow before [TWh/a]"] + (
                        r["world import after [TWh/a]"] - r["world import before [TWh/a]"])
        new[eu] = (total - new.sum(axis=1)).clip(lower=0.0)
        # the copies are extendable at zero capital cost (p_nom_opt = the peak the solver
        # happened to dispatch): their capacity follows the moved dispatch
        g_ = n.generators.loc[new.columns]
        peak = new.max()
        if not g_.p_nom_extendable.all() or (g_.capital_cost.abs() > 0).any() \
                or (peak > g_.p_nom_max + 1e-3).any() \
                or (n.get_switchable_as_dense("Generator", "p_max_pu")[new.columns] < 1).any().any():
            raise ValueError(f"{fuel}: world-market generators not free to move "
                             "(fixed capacity, capital cost, p_nom_max or p_max_pu < 1)")
        mc = n.get_switchable_as_dense("Generator", "marginal_cost")[new.columns]
        old = p.reindex(columns=new.columns, fill_value=0.0)
        # PyPSA-Eur's cost noise: the copies differ by ~1e-4 EUR/MWh
        dcost = float(((new - old) * mc * w.values[:, None]).sum().sum())
        rows.append({
            "fuel": fuel, "country": "EU",
            "world import before [TWh/a]": float((p[eu] * w).sum()) / 1e6 / nyears,
            "world import after [TWh/a]": float((new[eu] * w).sum()) / 1e6 / nyears,
            "objective change [EUR]": dcost,
        })
        for g in new:
            n.generators_t.p[g] = new[g].values
        n.generators.loc[new.columns, "p_nom_opt"] = np.maximum(peak, 0.0)
        assert np.allclose(n.generators_t.p[world].sum(axis=1), total, atol=1e-6)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pypsa_eur", type=Path)
    ap.add_argument("run")
    ap.add_argument("--horizons", nargs="+", default=None)
    ap.add_argument("--fuels", nargs="+", default=None,
                    help="default: the run's import_limits.uncapped_imports that are pools")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.path.insert(0, str(a.pypsa_eur.resolve()))
    from scripts._import_limits_config import POOL_OF

    nets = a.pypsa_eur / "results" / a.run / "networks"
    horizons = a.horizons or sorted(f.stem.split("_")[1] for f in nets.glob("solved_*.nc")
                                    if f.stem.count("_") == 1)
    for h in horizons:
        fn = nets / f"solved_{h}.nc"
        n = pypsa.Network(fn)
        meta = getattr(n, "meta", {}) or {}
        if FLAG in meta:
            logger.info(f"{fn}: already corrected ({meta[FLAG]}), skipped")
            continue
        il = meta.get("import_limits", {}) or {}
        if il.get("uncapped_pool_tie_break", False):
            logger.info(f"{fn}: solved with the tie-break, the correction would be a no-op")
        fuels = a.fuels or [f for f in (il.get("uncapped_imports", []) or []) if f in POOL_OF]
        report = correct(n, fuels)
        with pd.option_context("display.width", 200, "display.precision", 2):
            logger.info(f"{fn} ({', '.join(fuels)}):\n{report.to_string(index=False)}")
        if a.dry_run:
            continue
        n.meta[FLAG] = (f"world-market import copies of {', '.join(fuels)} reallocated by "
                        "PATEX_PyPSA scripts/correct_pool_origin.py (tie-break allocation)")
        backup = nets / f"solved_{h}_before_pool_correction.nc"
        fn.rename(backup)
        n.export_to_netcdf(fn)
        logger.info(f"{fn}: corrected (original kept as {backup.name})")


if __name__ == "__main__":
    main()
