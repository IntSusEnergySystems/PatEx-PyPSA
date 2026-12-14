"""
Write a pypsa2html project config for one PyPSA-Eur run of the soft-link.

pypsa2html detects the clustered buses (``BE0 0AC`` ...) as nodes; country pages need
explicit ``nodes.groups``. They are built from ``n.buses.country`` of a solved network
(never from name prefixes), so any country set works.

    python scripts/pypsa2html_config.py <pypsa-eur dir> <run name> <out.yaml> [--html-dir DIR]
        [--reference results/<run>/statistics_2025.csv]

Run in an environment with pypsa (the PyPSA-Eur pixi env).
"""

import argparse
from pathlib import Path

import pypsa
import yaml

COUNTRY_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CZ": "Czechia", "DE": "Germany",
    "DK": "Denmark", "EE": "Estonia", "ES": "Spain", "FI": "Finland", "FR": "France",
    "GR": "Greece", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SE": "Sweden", "SI": "Slovenia",
    "SK": "Slovakia", "GB": "Great Britain", "CH": "Switzerland", "NO": "Norway",
    "AL": "Albania", "BA": "Bosnia and Herzegovina", "ME": "Montenegro",
    "MK": "North Macedonia", "RS": "Serbia", "XK": "Kosovo",
}


#: EU Member States: the "EU" group of the report (the PatEx region of the import caps;
#: the modelled non-EU countries, GB, NO, CH..., stay outside it)
EU27 = {
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
}



#: key-figures page: the table, the electricity mix (stacked areas, 2025 to 2040) and
#: the capacity bar charts (PV, wind, batteries, electrolysis; storage by type);
#: emissions page: by sector and by source
PLOTS = {
    "key_figures_ghg": False,
    "key_figures_costs": False,
    "key_figures_capacities": False,
    "key_figures_elec_mix": True,
    "key_figures_capacity_overview": True,
    "key_figures_storage_overview": True,
    "key_figures_res_share": True,
    "ghg_cum_by_sector": False,
    # these two read one bidding zone's electricity price: without bidding-zone
    # pages they have nothing to show (Julien, 2026-12-09)
    "dh_by_price": False,
    "dh_electric_heat": False,
}

#: key figures left out of the table: the list asked for is system cost, net GHG,
#: capture (with its origins), storage, utilisation, final and primary energy,
#: self-sufficiency, net electricity import, battery discharge, curtailment and
#: price statistics; generation is in the mix chart, capacities in the bar charts
KPIS_OFF = [
    "co2_price", "ghg_cumulative",
    "elec_nuclear", "elec_solar", "elec_wind", "elec_gas",
    "cap_solar", "cap_onwind", "cap_offwind", "cap_nuclear", "cap_gas_power",
    "cap_battery", "cap_electrolysis", "cap_power_to_heat", "cap_ccs",
    "storage_battery", "storage_thermal", "storage_h2",
]


def country_groups(network_file):
    n = pypsa.Network(network_file)
    # Electricity buses carry the node locations pypsa2html detects.
    buses = n.buses[(n.buses.carrier == "AC") & n.buses.country.ne("")]
    members = buses.groupby("country").apply(lambda b: sorted(set(b.location)))
    return {c: m for c, m in members.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    p.add_argument("pypsa_eur", type=Path)
    p.add_argument("run")
    p.add_argument("out", type=Path)
    p.add_argument("--html-dir", default="results/{scenario}/html")
    p.add_argument(
        "--reference",
        default=None,
        help="statistics file of scripts/build_statistics_2025.py, relative to the "
        "PyPSA-Eur dir: drawn as a '2025 statistics' column before the horizons",
    )
    a = p.parse_args()

    results = Path("results") / a.run
    networks = sorted(f for f in (a.pypsa_eur / results / "networks").glob("solved_*.nc")
                      if f.stem.count("_") == 1 and f.stem.split("_")[1].isdigit())
    if not networks:
        raise SystemExit(f"no solved networks under {a.pypsa_eur / results}")
    groups = country_groups(networks[0])
    countries = sorted(groups)
    eu = [c for c in countries if c in EU27]
    # the report node of the EU supply region: the EU group, or all countries when
    # the run has no country outside the EU
    supply_node = "EU" if eu and len(eu) < len(countries) else "ALL"

    config = {
        "root": str(a.pypsa_eur.resolve()),
        "project": {
            "name": "CAN Europe PAC 2.0 — PyPSA-Eur",
            "subtitle": f"PatEx → PyPSA-Eur soft-link, run {a.run}",
        },
        # flows under 0.1 TWh (library default) were dropped per node, which left
        # small countries (LU) visibly unbalanced
        "model": {
            "network_pattern": "networks/solved_{horizon}.nc",
            "flow_threshold": 0.01,
            **(
                {"reference": {"year": 2025, "file": a.reference, "label": "statistics"}}
                if a.reference
                else {}
            ),
        },
        "nodes": {
            "detect": True,
            "focus": countries[0],
            "labels": {c: COUNTRY_NAMES.get(c, c) for c in countries},
            "aggregate": {"enabled": True, "code": "ALL", "label": "All countries"},
            "groups": [
                {"code": c, "label": COUNTRY_NAMES.get(c, c), "members": groups[c]}
                for c in countries
            ]
            + (
                [{"code": "EU", "label": "EU countries",
                  "members": sorted(m for c in eu for m in groups[c])}]
                if supply_node == "EU"
                else []
            ),
        },
        "scenarios": [
            {
                "name": a.run,
                "label": a.run,
                "results_dir": str(results),
                "resources_dir": str(Path("resources") / a.run),
            }
        ],
        "landing": {"scenario": a.run, "node": countries[0], "page": "key_figures"},
        # pages per country, EU and all countries only, never per bidding zone, not
        # even built (Julien, 2026-12-09; key figures, emissions and Sankeys since
        # 2026-12-01); the imports page only for the EU region (Julien, 2026-12-09)
        "output": {
            "dir": a.html_dir,
            "plotly": "cdn",
            "real_node_pages": False,
            "page_nodes": {"supply": [supply_node]},
            # Sankeys (Julien, 2026-12-01): sources are local production and imports
            # only (the EU pools drawn as imports / exports); links under 0.05 % of the
            # region's final energy (carbon: gross carbon) hidden
            "sankey_merge_trade": True,
            "sankey_min_share": 0.0005,
        },
        # existing electricity transmission grid at its tariff cost (ENTSO-E unit
        # transmission tariffs 2025 x national consumption), written by
        # scripts/build_network_costs.py; replaces the replacement-value annuity of the
        # existing lines in the tariff view of the costs page
        "features": {
            # supply page (user, 2026-12-11): the imports section shows the PatEx "EU"
            # region of the import caps only; the self-sufficiency chart the EU and the
            # whole modelled area (no single country)
            "supply_regions": ["EU"],
            "self_sufficiency_regions": ["EU", "Europe"],
            "network_costs": {
                "file": "csvs/network_costs_calibrated.csv",
                "tariff_area": "national",
            }
        },
        "plots": PLOTS,
        "kpis": [{"id": k, "enabled": False} for k in KPIS_OFF],
    }
    a.out.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True))
    print(f"{a.out}: countries {countries}")


if __name__ == "__main__":
    main()
