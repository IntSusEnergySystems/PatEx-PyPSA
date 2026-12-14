"""
Post-process correction of a run solved with ``import_limits.export_share_basis:
production`` (the default before 2026-12-10): applies the limits of ``export_share_basis:
surplus`` to the solved networks without solving again.

With the production basis, a non-PatEx country's net fossil oil flow into the EU-wide
pool was limited to share x its production in the solution. The rest of its crude
(sold to the world market) had no outlet in the model, so the country produced only its
own oil use / (1 - share) and its exports followed its own use (-ens-oil 2030: Norway
produced 325 of its 951 TWh cap and sent 239 TWh to the EU). With the surplus basis
the limit is share x (its production cap of the horizon - its own fossil oil use D), and
share x cap; the share is the part of its oil exports going to the EU.

The solved network is moved to the solution the surplus basis gives at these prices: the
country's oil production is discounted (``outside_production_discount``) below the
world-market import, so more of its production replaces world imports until the new
limit or its production cap binds. Per horizon and country with an ``export_share``
constraint:

    delta = min(f cap + (1 - f) D - production, cap - production, f cap - net)   [MWh]

(f = the new share; the first term is the solver's form of net <= f (cap - D), not
binding for a net importer)

added to the country's ``oil production`` generators and taken off the EU's
world-market oil import generator (same EU-wide oil bus: every energy balance is kept),
hour by hour in proportion to that import's dispatch, and split over the country's
production generators as their annual dispatch (extendable at zero capital cost: their
``p_nom_opt``, the solved peak, follows). Nothing else
moves: a country whose production is at its cap (GB in -ens-oil) keeps its flows. The
objective changes by the cost difference of the moved energy (the production discount
and PyPSA-Eur's cost noise: about -0.1 EUR/MWh).

    python scripts/correct_export_share.py <pypsa-eur dir> <run> [--shares <csv>]
        [--horizons 2030 2035 2040] [--dry-run]

``--shares``: default the fork's ``data/fossil_export_shares_destination.csv``. To
redo a correction, copy ``solved_<h>_before_export_share_correction.nc`` back to
``solved_<h>.nc`` first. The solved
network ``solved_<h>.nc`` is kept as ``solved_<h>_before_export_share_correction.nc``
and replaced by the corrected one (``n.meta["export_share_correction"]``; a second call
skips it). The ``export_share`` constraints get the new share as ``constant``; their
``mu`` is the old dual. Run in the PyPSA-Eur pixi env (needs pypsa and the fork's
``scripts``).
"""

import argparse
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa

logger = logging.getLogger("correct_export_share")

FLAG = "export_share_correction"


def net_fossil_flow(n: pypsa.Network, country: str, buses: set[str], gen_ct, link_ct,
                    green_gens, green_links) -> float:
    """Net annual flow of ``country`` into the oil pool minus its green liquids [MWh],
    as ``solve_network.add_export_share_limits`` writes it, from the solution."""
    w = n.snapshot_weightings.generators
    gens = n.generators.index[n.generators.bus.isin(buses) & gen_ct.eq(country).values]
    gens = gens.difference(green_gens)
    flow = n.generators_t.p.reindex(columns=gens, fill_value=0.0).sum(axis=1)
    for col in sorted(x for x in n.links if x.startswith("bus") and x[3:].isdigit()):
        links = n.links.index[n.links[col].isin(buses) & link_ct.eq(country).values]
        if col != "bus0":
            links = links.difference(green_links)
        if len(links):
            pk = getattr(n.links_t, f"p{col[3:]}")
            flow -= pk.reindex(columns=links, fill_value=0.0).sum(axis=1)
    return float((flow * w).sum())


def correct(n: pypsa.Network, shares: pd.Series) -> pd.DataFrame:
    from scripts._import_limits_config import GREEN_LIQUIDS, IMPORT_FUELS
    from scripts.prepare_sector_network import component_countries, pool_buses

    w = n.snapshot_weightings.generators
    nyears = float(w.sum()) / 8760.0
    twh = lambda mwh: mwh / 1e6 / nyears  # noqa: E731
    gen_ct = component_countries(n, "Generator")
    link_ct = component_countries(n, "Link")
    buses = set(pool_buses(n, "oil"))
    green_gens = n.generators.index[n.generators.carrier.isin(GREEN_LIQUIDS["Generator"])]
    green_links = n.links.index[n.links.carrier.isin(GREEN_LIQUIDS["Link"])]
    gc = n.global_constraints
    caps = gc[gc.type == "domestic_limit"].set_index("carrier_attribute").constant
    _, carriers = IMPORT_FUELS["oil"]
    world = n.generators.index[n.generators.carrier.isin(carriers)
                               & n.generators.bus.isin(buses)]
    eu = world[gen_ct.reindex(world).isna().values]
    if len(eu) != 1:
        raise ValueError(f"expected one EU world-market oil generator, got {list(eu)}")
    eu = eu[0]
    p = n.generators_t.p
    pmax = n.get_switchable_as_dense("Generator", "p_max_pu")
    mc = n.get_switchable_as_dense("Generator", "marginal_cost")
    rows = []
    for name, glc in gc[gc.type == "export_share"].iterrows():
        fuel, _, ct = glc.carrier_attribute.partition("|")
        if ct not in shares.index or f"{fuel}|{ct}" not in caps.index:
            logger.info(f"{name}: no new share or no domestic cap, skipped")
            continue
        cap = float(caps[f"{fuel}|{ct}"])
        prod = n.generators.index[(n.generators.carrier == "oil production")
                                  & gen_ct.eq(ct).values]
        if prod.empty:
            continue
        if set(n.generators.loc[prod, "bus"]) != {n.generators.at[eu, "bus"]}:
            raise ValueError(f"{ct}: oil production not on the bus of {eu}")
        net = net_fossil_flow(n, ct, buses, gen_ct, link_ct, green_gens, green_links)
        produced = float((p[prod].sum(axis=1) * w).sum())
        f = float(shares[ct])
        fossil = n.generators.index[n.generators.bus.isin(buses) & gen_ct.eq(ct).values]
        fossil = fossil.difference(green_gens)
        own = float((p[fossil].sum(axis=1) * w).sum()) - net  # D: own fossil oil use
        limit = f * (cap - own)
        delta = max(0.0, min(f * cap + (1 - f) * own - produced, cap - produced,
                             f * cap - net))
        eu_energy = float((p[eu] * w).sum())
        if delta > eu_energy:
            raise ValueError(f"{ct}: {twh(delta):.1f} TWh to move, EU world import "
                             f"only {twh(eu_energy):.1f}")
        add = p[eu] * (delta / eu_energy) if eu_energy > 0 else p[eu] * 0.0
        # the production generators are extendable at zero capital cost (p_nom_opt =
        # the peak the solver dispatched; the annual cap is the domestic_limit): their
        # capacity follows the moved dispatch, split as the solver split the energy
        g_ = n.generators.loc[prod]
        if not g_.p_nom_extendable.all() or (g_.capital_cost.abs() > 0).any() \
                or (pmax[prod] < 1).any().any():
            raise ValueError(f"{ct}: oil production not free to move (fixed capacity, "
                             "capital cost or p_max_pu < 1)")
        energy = (p[prod] * w.values[:, None]).sum()
        weights = energy / energy.sum() if energy.sum() > 0 else \
            pd.Series(1.0 / len(prod), index=prod)
        moved = pd.DataFrame({g: add * weights[g] for g in prod})
        dcost = float(((moved * mc[prod]).sum(axis=1) - add * mc[eu]).mul(w).sum())
        for g in prod:
            n.generators_t.p[g] = p[g] + moved[g]
            if n.generators_t.p[g].max() > g_.at[g, "p_nom_max"] + 1e-3:
                raise ValueError(f"{g}: above p_nom_max")
        n.generators.loc[prod, "p_nom_opt"] = np.maximum(
            n.generators.loc[prod, "p_nom_opt"], n.generators_t.p[prod].max())
        n.generators_t.p[eu] = p[eu] - add
        n.global_constraints.at[name, "constant"] = float(shares[ct])
        rows.append({
            "country": ct, "cap [TWh/a]": twh(cap), "share old": glc.constant,
            "share new": float(shares[ct]),
            "production before [TWh/a]": twh(produced),
            "production after [TWh/a]": twh(produced + delta),
            "net flow before [TWh/a]": twh(net), "net flow after [TWh/a]": twh(net + delta),
            "own use [TWh/a]": twh(own), "limit [TWh/a]": twh(limit),
            "objective change [EUR]": dcost,
        })
    if rows:
        assert (n.generators_t.p[eu] >= -1e-6).all()
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pypsa_eur", type=Path)
    ap.add_argument("run")
    ap.add_argument("--shares", type=Path, default=None,
                    help="default: <pypsa_eur>/data/fossil_export_shares_destination.csv")
    ap.add_argument("--horizons", nargs="+", default=None)
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.path.insert(0, str(a.pypsa_eur.resolve()))
    fn_shares = a.shares or a.pypsa_eur / "data" / "fossil_export_shares_destination.csv"
    df = pd.read_csv(fn_shares, comment="#")
    shares = df[df.fuel == "oil"].set_index("country").share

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
        basis = (meta.get("import_limits", {}) or {}).get("export_share_basis", "production")
        if basis == "surplus":
            logger.info(f"{fn}: solved with export_share_basis: surplus, nothing to correct")
            continue
        report = correct(n, shares)
        with pd.option_context("display.width", 250, "display.precision", 3):
            logger.info(f"{fn}:\n{report.to_string(index=False)}")
        if a.dry_run or report.empty:
            continue
        n.meta[FLAG] = (f"oil export shares on the surplus ({fn_shares.name}), "
                        "applied by PATEX_PyPSA scripts/correct_export_share.py")
        backup = nets / f"solved_{h}_before_export_share_correction.nc"
        if backup.exists():  # a redo: the original is already kept
            fn.unlink()
        else:
            fn.rename(backup)
        n.export_to_netcdf(fn)
        logger.info(f"{fn}: corrected (original kept as {backup.name})")


if __name__ == "__main__":
    main()
