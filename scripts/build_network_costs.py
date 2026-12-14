"""
Existing electricity transmission grid at its tariff cost, per report node.

PyPSA-Eur charges the existing lines at their replacement-value annuity at every horizon
(``s_nom_min`` = previous ``s_nom_opt``, no vintage), and it has no grid inside a node.
The report's tariff view (pypsa2html ``features.network_costs``, the four-layer
convention of pypsa-wal's ``network_costs_calibrated.csv``) puts in its place what the
existing regulated grid costs its users today:

    L1+L3 (existing grid, capital and operation, constant 2025 level)
        = (infrastructure + system services) of the TSO part of ENTSO-E's
          unit transmission tariff 2025 (EUR/MWh, Chart 7.6)
          x national final electricity consumption 2024 (TWh: Eurostat nrg_bal_c,
            GB DUKES, CH BFE; the "2025 statistics" of the report, rows elc_fe and bev_fe)
          x the node's share of the country's electricity load

The node share is that of the PyPSA-Eur baseline load (carrier ``electricity``) of each
horizon's network; it only matters for countries split into bidding zones. Losses
(the third TSO component) are energy, already paid in the model's generation costs, and
are left out. The new lines and interconnections the model builds (L2) are added by
pypsa2html from the solved networks.

Method, sources and caveats: fork ``docs/reporting.md`` ("Transmission network costs").

    python scripts/build_network_costs.py <pypsa-eur dir> <run>
        [--components data/transmission_tariffs/tso_components_2025.csv]
        [--statistics results/<run>/statistics_2025.csv]
        [--out results/<run>/csvs/network_costs_calibrated.csv]

Run in the PyPSA-Eur pixi env (needs pypsa).
"""

import argparse
import logging
from pathlib import Path

import pandas as pd
import pypsa

logger = logging.getLogger("network_costs")

#: rows of the statistics' final-energy matrix that are electricity
ELECTRICITY_ROWS = r"^(elc|bev)_fe>"

ITEMS = {
    "infrastructure": "TSO infrastructure: ENTSO-E unit transmission tariff 2025 x "
    "national electricity consumption 2024",
    "system_services": "TSO system services: ENTSO-E unit transmission tariff 2025 x "
    "national electricity consumption 2024",
}
SHARE_ITEM = "share of national electricity offtake (PyPSA-Eur baseline load)"


def national_consumption(statistics: Path) -> pd.Series:
    """TWh/a of final electricity consumption per country."""
    s = pd.read_csv(statistics)
    s = s[(s["table"] == "indicator.fec_matrix") & s["row"].str.match(ELECTRICITY_ROWS)]
    return s.groupby("node")["value"].sum()


def load_shares(n: pypsa.Network) -> pd.DataFrame:
    """Share of each electricity location in its country's baseline load."""
    loads = n.loads[n.loads.carrier == "electricity"]
    weights = n.snapshot_weightings.generators
    # time-varying p_set where the network has one, the static value otherwise
    energy = loads.p_set * weights.sum()
    varying = loads.index.intersection(n.loads_t.p_set.columns)
    energy.loc[varying] = n.loads_t.p_set[varying].mul(weights, axis=0).sum()
    buses = n.buses.loc[loads.bus]
    frame = pd.DataFrame({
        "location": buses["location"].to_numpy(),
        "country": buses["country"].to_numpy(),
        "energy": energy.to_numpy(),
    }).groupby(["country", "location"], as_index=False)["energy"].sum()
    frame["share"] = frame["energy"] / frame.groupby("country")["energy"].transform("sum")
    return frame


def build(networks: dict[int, pypsa.Network], components: pd.DataFrame,
          consumption: pd.Series) -> pd.DataFrame:
    rows = []
    missing = set()
    for year, n in networks.items():
        shares = load_shares(n)
        multi = shares.groupby("country")["location"].transform("size") > 1
        for (_, r), is_multi in zip(shares.iterrows(), multi):
            c = r["country"]
            if c not in components.index or c not in consumption.index:
                missing.add(c)
                continue
            for comp, item in ITEMS.items():
                # EUR/MWh x TWh = MEUR
                value = components.at[c, comp] * consumption[c] * r["share"]
                rows.append((r["location"], "electricity_transmission", "tariff", "L1+L3",
                             item, year, value))
            if is_multi:
                rows.append((r["location"], "electricity_transmission", "share", "share",
                             SHARE_ITEM, year, r["share"]))
    if missing:
        logger.warning("no tariff or consumption for %s: no tariff view there", sorted(missing))
    return pd.DataFrame(rows, columns=["node", "network", "view", "layer", "item", "year",
                                       "value"])


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    p.add_argument("pypsa_eur", type=Path)
    p.add_argument("run")
    p.add_argument("--components", type=Path,
                   default=Path("data/transmission_tariffs/tso_components_2025.csv"))
    p.add_argument("--statistics", type=Path, default=None)
    p.add_argument("--out", type=Path, default=None)
    a = p.parse_args()

    results = a.pypsa_eur / "results" / a.run
    statistics = a.statistics or results / "statistics_2025.csv"
    out = a.out or results / "csvs" / "network_costs_calibrated.csv"
    components = pd.read_csv(
        a.components if a.components.is_absolute() else a.pypsa_eur / a.components,
        index_col="country", comment="#",
    )
    consumption = national_consumption(
        statistics if statistics.is_absolute() else a.pypsa_eur / statistics
    )
    networks = {
        int(f.stem.split("_")[-1]): pypsa.Network(f)
        for f in sorted((results / "networks").glob("solved_*.nc"))
        # solved_<horizon>.nc only (not e.g. solved_<h>_before_pool_correction.nc)
        if f.stem.split("_")[-1].isdigit() and f.stem.count("_") == 1
    }
    if not networks:
        raise SystemExit(f"no solved networks under {results}")
    table = build(networks, components, consumption)
    out.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out, index=False)
    totals = table[table.view == "tariff"].groupby("year")["value"].sum()
    logger.info("%s: %d rows; existing grid, all nodes (MEUR/a): %s", out, len(table),
                totals.round(0).to_dict())


if __name__ == "__main__":
    main()
