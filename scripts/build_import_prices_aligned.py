"""
World-market import prices aligned with the model's own cost assumptions (fork
``data/import_prices_aligned.csv``, ``import_limits.import_prices``).

Hampp, Düren, Brown (2023, PLOS ONE 18(2) e0281380; results Zenodo 7293102, CC BY 4.0)
optimised each supply chain (renewables, electrolysis, synthesis, storage, transport to
Germany) with their own cost data (technology-data v0.4.0, EUR2015) at a 10 % WACC. Their
designs (installed capacities from hourly renewable profiles at the exporter's sites) are
kept; each component is re-costed with what the model uses:

* investment, lifetime, FOM of technology-data v0.15.0 (the model's, EUR2025), for every
  technology of the chain (same units; methanolisation kW -> MW);
* cost of capital: 7 % (PyPSA-Eur's default, as for plants in Europe), pipelines 4 %
  (fork ``network_costs.discount_rate`` for ``H2 (g) pipeline``);
* electrolyser efficiency: ours is lower than Hampp's (TRACE ``efficiencies.csv``), so the
  renewables, batteries and electrolysers of the design are scaled by eff_Hampp / eff_ours
  (the same hydrogen out of the same plant shape);
* H2 by pipeline: only the leg outside the EU (Hampp's route length minus his ES -> DE
  length, which the model's own H2 network covers), with the hydrogen measured at the EU
  border (no pipeline losses on the EU leg, 2.1 %/1000 km).

Each design is a feasible plant, so the cost of any of Hampp's designs (years 2030, 2040,
2050; WACC 10 % and 5 %) is an upper bound of the optimum with our costs: the price of a
year is the lowest over the designs. EUR2015 -> EUR2025 with the euro-area HICP (1.2876).

    python scripts/build_import_prices_aligned.py <fork>/data/import_prices <out.csv> [table.csv]

Inputs under <dir>: hampp_results/results.csv, hampp_inputs/costs_{2030,2040,2050}.csv,
technology_data_v0.15.0/costs_{2030,2040,2050}.csv. Pure pandas.
"""

import argparse
import re
from pathlib import Path

import pandas as pd

HICP = 1.2876  # euro area, Eurostat prc_hicp_aind CP00 EA20, 2025 / 2015
R, R_NET = 0.07, 0.04
NET = {"H2 (g) pipeline", "H2 (g) submarine pipeline"}
YEARS = (2030, 2040, 2050)
EFF_HAMPP = {2030: 0.68, 2040: 0.715, 2050: 0.75}  # TRACE data/efficiencies.csv
EU_LEG_KM = {"MA": 2193.0}  # Hampp's ES -> DE pipeline length (his ES chain)
PIPE_LOSS = 0.979  # per 1000 km (TRACE efficiencies.csv, H2 (g) pipeline)
RENAME = {"pvplantA": "solar-utility", "pvplantB": "solar-utility",
          "windonshoreA": "onwind", "windonshoreB": "onwind", "windoffshore": "offwind"}
ALIAS = {"hydrogen storage tank incl. compressor":
         "hydrogen storage tank type 1 including compressor"}
UNIT = {"methanolisation": 1000.0}  # ours EUR/kW_MeOH, Hampp EUR/MW_MeOH
UPSTREAM = {"solar-utility", "onwind", "offwind", "electrolysis", "battery inverter",
            "battery storage"}
CHAINS = {"H2": "pipeline-h2", "NH3": "shipping-lnh3", "methanol": "shipping-meoh"}
EU = {"DE", "DK", "ES"}  # EU exporters of the study: not imports
WACC = {"homogeneous": 0.10, "lowhomogeneous": 0.05}


def annuity(r, n):
    return r / (1 - (1 + r) ** -n)


def tech(name):
    name = re.sub(r" [0-9.]+$", "", name)
    name = re.sub(r" \((exp|imp)\)$", "", name)
    return RENAME.get(name, name)


def load_costs(fn):
    return pd.read_csv(fn).set_index(["technology", "parameter"])["value"]


def chain_price(sub, d, y, exporter, esc, r0, hampp, ours):
    """EUR2025/MWh of design ``sub`` (year d, WACC r0) re-costed for year y."""
    cost = sub[sub.category == "cost"].set_index("subcategory").value
    cap = sub[sub.category == "installed capacity"].set_index("subcategory").value
    demand = sub[sub.subcategory == "Total demand"].value.iloc[0]
    h, o = hampp[d], ours[y]
    f_eff = EFF_HAMPP[d] / o["electrolysis", "efficiency"]
    total = 0.0
    for name, v in cost.items():
        t = tech(name)
        if (t, "lifetime") not in h.index:  # zero-cost placeholders (buffers, convoys)
            total += v
            continue
        k_h = h[t, "investment"] * (annuity(r0, h[t, "lifetime"]) + h.get((t, "FOM"), 0) / 100)
        r = R_NET if t in NET else R
        to = ALIAS.get(t, t)
        k_o = (o[to, "investment"] * UNIT.get(t, 1.0) / HICP
               * (annuity(r, o[to, "lifetime"]) + o.get((to, "FOM"), 0) / 100))
        v = v * k_o / k_h
        if t in UPSTREAM:
            v *= f_eff
        if t == "H2 (g) pipeline" and esc == "pipeline-h2" and exporter in EU_LEG_KM:
            km = cost[name] / cap[name] / k_h
            v *= (km - EU_LEG_KM[exporter]) / km
        total += v
    if esc == "pipeline-h2" and exporter in EU_LEG_KM:
        demand /= PIPE_LOSS ** (EU_LEG_KM[exporter] / 1000)  # hydrogen at the EU border
    return total / demand * HICP


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("table", type=Path, nargs="?")
    a = p.parse_args()
    res = pd.read_csv(a.data / "hampp_results/results.csv", sep=";")
    res = res[res.scenario.isin(["default", "lowhomogeneous"])
              & res.esc.isin(CHAINS.values())]
    hampp = {y: load_costs(a.data / f"hampp_inputs/costs_{y}.csv") for y in YEARS}
    ours = {y: load_costs(a.data / f"technology_data_v0.15.0/costs_{y}.csv") for y in YEARS}
    rows = []
    for (ex, esc), g in res.groupby(["exporter", "esc"]):
        for y in YEARS:
            best = min((chain_price(s, d, y, ex, esc, WACC[w], hampp, ours), f"{d}/{w}")
                       for (d, w), s in g.groupby(["year", "wacc"]))
            rows.append(dict(exporter=ex, chain=esc, year=y, price=best[0], design=best[1]))
    table = pd.DataFrame(rows)
    if a.table:
        table.round(2).to_csv(a.table, index=False)
    out = []
    for carrier, esc in CHAINS.items():
        t = table[(table.chain == esc) & ~table.exporter.isin(EU)]
        if carrier == "H2":
            t = t[t.exporter == "MA"]  # user, 2026-12-10
        else:  # cheapest non-EU exporter over the horizons
            ex = t.groupby("exporter").price.mean().idxmin()
            t = t[t.exporter == ex]
        out.append(t.assign(carrier=carrier))
    out = pd.concat(out)[["carrier", "year", "price", "exporter", "chain", "design"]]
    header = (
        "# World-market import prices per horizon (import_limits.import_prices), EUR2025/MWh LHV\n"
        "# at the EU border, aligned with the model's cost assumptions: Hampp, Dueren, Brown\n"
        "# (2023), PLOS ONE 18(2) e0281380, optimal chain designs (Zenodo 7293102, CC BY 4.0)\n"
        "# re-costed with technology-data v0.15.0 (all technologies), 7 % cost of capital\n"
        "# (pipelines 4 %), our electrolyser efficiency, H2 pipeline leg outside the EU only;\n"
        "# lowest cost over Hampp's designs (design = year/WACC case): an upper bound.\n"
        "# H2 by pipeline from Morocco (MA, user 2026-12-10); NH3 and methanol by ship from the\n"
        "# cheapest non-EU exporter (AR: Argentina). Built by PATEX_PyPSA\n"
        "# scripts/build_import_prices_aligned.py; method: docs/energy.md.\n")
    a.out.write_text(header + out.round(2).to_csv(index=False))
    print(out.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
