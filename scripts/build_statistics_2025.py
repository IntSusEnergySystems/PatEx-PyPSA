"""
Statistics column "2025" of the pypsa2html reports: today's system next to the horizons.

Writes a long table in pypsa2html's ``summary.csv`` format (``node, table, row, year,
value, unit, source``) that pypsa2html's ``model.reference`` option draws in front of
the planning horizons. One row set per report node (bidding zones, countries, the EU
group, all countries):

* capacities (``capacity.*``, ``network_capacity.*``): the existing fleet of the
  PyPSA-Eur base-year network ``existing-2025`` (powerplantmatching, IRENA 2025,
  rooftop shares), read with pypsa2html's own tables so the rows match the scenario
  columns; gas units re-dated with the closure age of ``existing_lifetime`` (37 years)
  from ``powerplants.csv``; batteries (energy and power, every country, summed into the
  groups) from the fork's ``data/existing_batteries/existing_batteries_2025.csv`` (option
  ``existing_batteries``: SolarPower Europe, national statistics, rest of the EU by PV
  capacity);
* electricity generation (``balance.electricity``): Ember 2025;
* final energy (``indicator.fec_matrix``, rows ``<carrier>><sector>``): Eurostat
  ``nrg_bal_c`` 2024, GB DUKES 2026 table 1.1 (2024), CH BFE Gesamtenergiestatistik T17
  (2024);
* CO2 by sector (``indicator.ghg_sector``): Eurostat ``env_air_gge`` 2024, GB the UK
  inventory 2024.
* supply and trade per supply region (``supply.region``: the EU region and the whole
  modelled area ``Europe``): Eurostat balances and trade by partner; GB (DESNZ DUKES 1.1
  and 6.1) and CH (BFE) from their national balances, split by partner with the trade
  the reporting countries declare with them;
* PV and wind deployment pace (``trend.capacity``, MW/year): least-squares slope of
  Ember's installed capacity 2021-2025, for the key-figures extrapolation of 2025.

Also writes the capacity check against Ember 2025 (country x technology group, gaps
above ``--gap`` flagged). Mappings and their reasons: fork ``docs/reporting.md``.

    python scripts/build_statistics_2025.py <report pypsa2html.yaml> <existing-2025
        pypsa2html.yaml> <powerplants.csv> <data/statistics_2025> <out.csv>
        --check <ember_gap.csv> [--batteries <existing_batteries_2025.csv>]

``--batteries-only`` replaces only the battery rows of an existing ``<out.csv>`` (the
other inputs are then not read).

Run in the PyPSA-Eur pixi env with ``PYTHONPATH=<pypsa2html>/src``.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

logger = logging.getLogger("statistics_2025")

YEAR = 2025
TWH_PER_KTOE = 11.63e-3
TWH_PER_TJ = 1 / 3600

#: Eurostat / Ember / ISO codes that differ from the model's
TO_MODEL = {"EL": "GR", "UK": "GB", "GBR": "GB", "GRC": "GR"}

EU27 = {
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
}

# ---------------------------------------------------------------------------
# sources (one text per table and data set; pypsa2html prints them under the chart)
# ---------------------------------------------------------------------------
SRC_CAP = (
    "capacities: PyPSA-Eur existing fleet of the base year 2025 (powerplantmatching, "
    "IRENA statistics 2025, PV rooftop shares from IEA PVPS and national surveys); gas "
    "plants without a reported closure year retired at 37 years (Tong et al. 2019)"
)
SRC_BATTERY = (
    "batteries (utility and home, end 2025): SolarPower Europe, EU Battery Storage Market "
    "Review 2025 (January 2026) for the EU total, DE, IT, BG, NL, ES and GB; national "
    "statistics for PL, LU, SE, AT (end 2024), FR, FI, IE, CH; the rest of the EU split by "
    "PV capacity; power from published durations (PyPSA-Eur-CANEU existing_batteries)"
)
#: battery rows (energy: storage tables, as pypsa2html's ``Grid-scale battery`` = utility
#: + home stores; power: ``battery power`` = discharger output, its key figures)
BATTERY_ROWS = ("Grid-scale battery", "battery power")
#: fork data set of the existing batteries (set from ``--batteries`` in ``main``)
BATTERIES_CSV: Path | None = None
SRC_EMBER = (
    "electricity generation 2025, gross (including the plants' own use; about 5 % above "
    "net generation for the EU-27): Ember, Yearly electricity data (2026), CC-BY 4.0"
)
SRC_FEC = {
    "eurostat": "final energy 2024: Eurostat, complete energy balances nrg_bal_c (2026)",
    "dukes": "final energy GB 2024: DESNZ, DUKES 2026 table 1.1 (gross converted to net "
    "calorific values)",
    "bfe": "final energy CH 2024: BFE, Schweizerische Gesamtenergiestatistik 2025, T17",
}
SRC_CO2 = {
    "eurostat": "CO2 2024: Eurostat env_air_gge (EEA inventories, June 2026)",
    "uk": "CO2 GB 2024: UK greenhouse gas inventory (2026 submission)",
}

# ---------------------------------------------------------------------------
# capacities
# ---------------------------------------------------------------------------
#: rows of pypsa2html's capacity tables that statistics describe (no heating, H2,
#: grids, chargers: the base-year network holds model estimates for those)
POWER_ROWS = [
    "solar PV (ground)", "solar PV (rooftop)", "solar PV (tracking)", "onshore wind",
    "offshore wind", "offwind-float", "hydroelectricity", "nuclear", "CCGT", "OCGT",
    "CHP", "coal", "lignite", "oil",
]
OVERVIEW_POWER_ROWS = [
    "solar PV (ground)", "solar PV (rooftop)", "solar PV (tracking)", "onshore wind",
    "offshore wind", "offwind-float", "nuclear", "CCGT", "OCGT", "gas CHP",
]
OVERVIEW_STORAGE_ROWS = ["Pumped hydro storage", "Hydro reservoirs"]

GAS_LIFETIME = 37.0


def node_groups(report_cfg: dict) -> tuple[list[str], dict[str, list[str]]]:
    """Real locations and ``{group code: member locations}`` of a report config."""
    groups = {g["code"]: list(g["members"]) for g in report_cfg["nodes"].get("groups", [])}
    real = sorted({m for members in groups.values() for m in members})
    agg = report_cfg["nodes"].get("aggregate", {})
    if agg.get("enabled", True):
        groups[agg.get("code", "ALL")] = real
    return real, groups


def country_of(groups: dict[str, list[str]]) -> dict[str, str]:
    """Location -> country, from the two-letter country groups."""
    out = {}
    for code, members in groups.items():
        if len(code) == 2 and code.isalpha() and code.isupper() and code not in ("EU",):
            for m in members:
                out[m] = code
    return out


def gas_fleet(powerplants: Path, lifetime: float = GAS_LIFETIME) -> pd.DataFrame:
    """CCGT / OCGT [MW] per bus in the base year, upstream's rule with ``lifetime``.

    Same steps as ``add_existing_baseyear``: natural gas units take their technology
    (CCGT or OCGT, others dropped), a missing DateIn the mean of their technology, a
    missing DateOut DateIn + ``lifetime``; units closed before ``YEAR`` or built after
    it are left out. Capacity is powerplantmatching's net electric MW.
    """
    pp = pd.read_csv(powerplants, index_col=0)
    gas = pp.loc[pp.Fueltype == "Natural Gas"].copy()
    gas["tech"] = gas.Technology
    gas = gas.loc[gas.tech.isin(["CCGT", "OCGT"])]
    gas["DateIn"] = gas.groupby("tech").DateIn.transform(lambda x: x.fillna(x.mean() // 1))
    gas["DateOut"] = gas.DateOut.combine_first(gas.DateIn + lifetime)
    gas = gas.loc[(gas.DateOut >= YEAR) & (gas.DateIn <= YEAR)]
    return gas.groupby(["bus", "tech"]).Capacity.sum().unstack(fill_value=0.0)


def network_capacities(existing_cfg: Path, real: list[str], gas: pd.DataFrame) -> pd.DataFrame:
    """Capacity rows per real location from the existing-2025 run, gas replaced."""
    from pypsa2html.config import load_config
    from pypsa2html.context import build_context
    from pypsa2html.extract.tables import (
        capacity_table,
        network_capacity_table,
        plant_capacity_table,
    )

    ctx = build_context(load_config(existing_cfg))
    col = str(YEAR)
    rows = []

    def take(node, key, table, keep):
        if table is None or col not in table.columns:
            return
        series = table[col].reindex(keep).dropna()
        for row, value in series.items():
            rows.append((node, key, row, float(value)))

    known = set(ctx.nodes.real_codes)
    for node in real:
        if node not in known:
            logger.warning("location %s not in the existing-2025 run: no capacities", node)
            continue
        power = capacity_table(ctx, node, "power")
        if power is not None:
            power = power.drop(index=[r for r in ("CCGT", "OCGT") if r in power.index])
        take(node, "capacity.power", power, [r for r in POWER_ROWS if r not in ("CCGT", "OCGT")])
        overview = network_capacity_table(ctx, node, "power")
        plants = plant_capacity_table(ctx, node)
        if overview is not None:
            overview = overview.drop(index=[r for r in ("nuclear", "CCGT", "OCGT", "gas CHP")
                                             if r in overview.index])
        if plants is not None:
            plants = plants.drop(index=[r for r in ("CCGT", "OCGT") if r in plants.index])
            overview = plants if overview is None else pd.concat([overview, plants])
        take(node, "network_capacity.power", overview,
             [r for r in OVERVIEW_POWER_ROWS if r not in ("CCGT", "OCGT")])
        take(node, "network_capacity.storage", network_capacity_table(ctx, node, "storage"),
             OVERVIEW_STORAGE_ROWS)
        for tech in ("CCGT", "OCGT"):
            mw = float(gas.get(tech, pd.Series(dtype=float)).get(node, 0.0))
            rows.append((node, "capacity.power", tech, mw))
            rows.append((node, "network_capacity.power", tech, mw))
    out = pd.DataFrame(rows, columns=["node", "table", "row", "value"])
    out["source"] = SRC_CAP
    out["unit"] = out.table.map(lambda t: "MWh" if t.endswith("storage") else "MW")
    return out, ctx


def battery_rows(countries: list[str], groups: dict[str, list[str]]) -> pd.DataFrame:
    """Battery fleet (``BATTERIES_CSV``) per country, energy (MWh) and power on the AC
    side (MW), plus the sums over every group whose countries all have a value. The rows
    are excluded from the generic group sums in ``main``."""
    df = pd.read_csv(BATTERIES_CSV, comment="#")
    df = df.loc[df.country.isin(countries)].groupby("country")[["e_nom_mwh", "p_nom_mw"]].sum()
    missing = sorted(set(countries) - set(df.index))
    if missing:
        logger.warning("batteries: no data for %s", missing)
    rows = []
    for ct, r in df.iterrows():
        for table in ("capacity.storage", "network_capacity.storage"):
            rows.append((ct, table, BATTERY_ROWS[0], r.e_nom_mwh, "MWh", SRC_BATTERY))
        rows.append((ct, "network_capacity.power", BATTERY_ROWS[1], r.p_nom_mw, "MW",
                     SRC_BATTERY))
    out = pd.DataFrame(rows, columns=["node", "table", "row", "value", "unit", "source"])
    return pd.concat([out, aggregate(out, groups, country_of(groups), countries)])


# ---------------------------------------------------------------------------
# Ember: generation 2025 and the capacity check
# ---------------------------------------------------------------------------
def read_ember(path: Path) -> pd.DataFrame:
    import pycountry

    e = pd.read_csv(path)
    e = e.loc[e["Area type"] == "Country or economy"].copy()
    def iso2(code):
        found = pycountry.countries.get(alpha_3=code) if isinstance(code, str) else None
        return TO_MODEL.get(code) or (found.alpha_2 if found else None)

    e["ct"] = e["ISO 3 code"].map(iso2)
    return e


#: Ember generation source -> model carrier (pypsa2html groups the mix by carrier)
EMBER_CARRIER = {
    "Solar": "solar", "Onshore wind": "onwind", "Offshore wind": "offwind-ac",
    "Hydro": "hydro", "Nuclear": "nuclear", "Bioenergy": "biomass", "Gas": "CCGT",
    "Hard coal": "coal", "Lignite": "lignite", "Coal": "coal",
    "Other fossil": "other fossil", "Other renewables": "other renewables",
}


def generation_rows(ember: pd.DataFrame, countries: list[str]) -> pd.DataFrame:
    """Ember's non-aggregated sources of 2025 (Europe file: onshore / offshore wind and
    hard coal / lignite split) as ``supply:<carrier>``; net imports as ``supply:AC``."""
    e = ember.loc[(ember.Year == YEAR) & ember.ct.isin(countries)
                  & ~ember["Is aggregated source"].astype(bool)]
    unknown = set(e["Electricity source"]) - set(EMBER_CARRIER) - {"Net imports"}
    if unknown:
        raise ValueError(f"Ember sources without a carrier: {sorted(unknown)}")
    rows = []
    for ct, g in e.groupby("ct"):
        gen = g.groupby("Electricity source")["Generation (TWh)"].sum()
        for source, twh in gen.items():
            if source == "Net imports" or pd.isna(twh) or twh == 0:
                continue
            rows.append((ct, f"supply:{EMBER_CARRIER[source]}", twh * 1e6))
        net = gen.get("Net imports", 0.0)
        if pd.notna(net) and net != 0:
            rows.append((ct, "supply:AC" if net > 0 else "withdrawal:AC", abs(net) * 1e6))
    out = pd.DataFrame(rows, columns=["node", "row", "value"])
    out["table"], out["unit"], out["source"] = "balance.electricity", "MWh/year", SRC_EMBER
    return out


#: deployment pace of the key-figures capacity chart: Ember capacity source -> panel
#: title of pypsa2html's capacity overview (``trend.capacity`` rows), and the years of
#: the least-squares fit. 2021-2025: over the countries with at least 0.5 GW, a linear
#: fit on these five years leaves the 2025 point on the line (median residual 0.005
#: years of slope, median R2 0.97), whereas fits starting 2015-2019 put 2025 0.3-1.8
#: years of slope above it (deployment accelerated): they underestimate today's pace.
TREND_SOURCES = {"Solar": "Solar PV", "Wind": "Wind"}
TREND_YEARS = (2021, 2025)
SRC_TREND = (
    f"recent deployment pace: Ember, Yearly electricity data (2026), installed capacity, "
    f"least-squares slope over {TREND_YEARS[0]}-{TREND_YEARS[1]}, drawn from the "
    f"{YEAR} bar"
)


def trend_rows(ember: pd.DataFrame, countries: list[str]) -> pd.DataFrame:
    """Recent PV and wind deployment pace per country [MW/year] (``trend.capacity``):
    least-squares slope of Ember's installed capacity over ``TREND_YEARS``. Slopes add
    up, so the groups get the sum of their countries (``aggregate``)."""
    import numpy as np

    years = list(range(TREND_YEARS[0], TREND_YEARS[1] + 1))
    e = ember.loc[ember.ct.isin(countries) & ember.Year.isin(years)
                  & ember["Electricity source"].isin(list(TREND_SOURCES))]
    cap = e.pivot_table(index=["ct", "Electricity source"], columns="Year",
                        values="Capacity (GW)", aggfunc="sum")
    rows = []
    for (ct, source), series in cap.iterrows():
        y = series.reindex(years).astype(float)
        if y.isna().any():
            logger.warning("Ember capacity %s %s incomplete over %s: no trend", ct, source,
                           TREND_YEARS)
            continue
        slope = np.polyfit(years, y.to_numpy(), 1)[0] * 1e3
        rows.append((ct, TREND_SOURCES[source], slope))
    out = pd.DataFrame(rows, columns=["node", "row", "value"])
    out["table"], out["unit"], out["source"] = "trend.capacity", "MW/year", SRC_TREND
    return out


#: check groups: Ember capacity source -> base-year network carriers (electric MW)
CHECK_GROUPS = {
    "Solar": ["solar", "solar rooftop", "solar-hsat"],
    "Wind": ["onwind", "offwind-ac", "offwind-dc", "offwind-float"],
    "Nuclear": ["nuclear"],
    "Gas": ["CCGT", "OCGT", "urban central gas CHP"],
    "Coal": ["coal", "lignite"],
    "Hydro": ["hydro", "ror", "PHS"],
    "Bioenergy": ["urban central solid biomass CHP"],
    "Other fossil": ["oil", "waste CHP"],
}


def capacity_check(ctx, ember: pd.DataFrame, gas: pd.DataFrame, countries: list[str],
                   gap: float) -> pd.DataFrame:
    """Base-year fleet (gas re-dated) vs Ember 2025 capacity, country x group [GW]."""
    n = ctx.networks[YEAR]
    country = n.buses.country
    parts = [
        pd.DataFrame({"carrier": n.generators.carrier,
                      "ct": country.reindex(n.generators.bus).values,
                      "mw": n.generators.p_nom_opt}),
        pd.DataFrame({"carrier": n.storage_units.carrier,
                      "ct": country.reindex(n.storage_units.bus).values,
                      "mw": n.storage_units.p_nom_opt}),
        pd.DataFrame({"carrier": n.links.carrier,
                      "ct": country.reindex(n.links.bus1).values,
                      "mw": n.links.p_nom_opt * n.links.efficiency}),
    ]
    fleet = pd.concat(parts)
    group = {c: g for g, cs in CHECK_GROUPS.items() for c in cs}
    fleet["group"] = fleet.carrier.map(group)
    fleet = fleet.dropna(subset=["group"])
    fleet = fleet.loc[fleet.group != "Gas"]
    model = fleet.groupby(["ct", "group"]).mw.sum() / 1e3
    gas_ct = gas.sum(axis=1).groupby(lambda bus: country.get(bus, bus[:2])).sum() / 1e3
    gas_ct.index = pd.MultiIndex.from_arrays([gas_ct.index, ["Gas"] * len(gas_ct)])
    model = pd.concat([model, gas_ct])
    # EU-wide fuel buses (EU coal, EU oil...) carry no country: not power plants
    model = model.loc[model.index.get_level_values(0).isin(countries)]
    e = ember.loc[(ember.Year == YEAR) & ember.ct.isin(countries)]
    stat = e.set_index(["ct", "Electricity source"])["Capacity (GW)"]
    stat = stat.loc[stat.index.get_level_values(1).isin(list(CHECK_GROUPS))]
    index = model.index.union(stat.index)
    t = pd.DataFrame({"model_GW": model.reindex(index), "ember_2025_GW": stat.reindex(index)})
    t = t.fillna(0.0)
    t = t.loc[t.sum(axis=1) > 0]
    t.index.names = ["country", "group"]
    t["gap_GW"] = t.model_GW - t.ember_2025_GW
    t["gap_pct"] = (t.model_GW / t.ember_2025_GW - 1) * 100
    t[f"above_{gap:g}pct"] = (t.gap_pct.abs() > gap) & (t.gap_GW.abs() >= 0.1)
    return t


# ---------------------------------------------------------------------------
# final energy (carrier > sector matrix, TWh)
# ---------------------------------------------------------------------------
#: Eurostat siec -> pypsa2html final carrier (top-level, non-overlapping codes)
SIEC_CARRIER = {
    "E7000": "elc_fe", "H8000": "vap_fe",
    "G3000": "gaz_fe", "R5300": "gaz_fe",
    "O4000XBIO": "pet_fe", "R5210P": "pet_fe", "R5210B": "pet_fe", "R5220P": "pet_fe",
    "R5220B": "pet_fe", "R5230P": "pet_fe", "R5230B": "pet_fe", "R5290": "pet_fe",
    "C0000X0350-0370": "cms_fe", "C0350-0370": "cms_fe", "P1000": "cms_fe",
    "S2000": "cms_fe",
    "R5110-5150_W6000RI": "enc_fe", "R5160": "enc_fe", "W6100_6220": "enc_fe",
    "W6210": "enc_fe",
    "RA410": "sth_fe", "RA600": "pac_fe", "RA200": "pac_fe",
}
#: Eurostat nrg_bal -> pypsa2html demand sector (aviation and shipping: domestic and
#: international, as PyPSA-Eur's kerosene for aviation and shipping)
BAL_SECTOR = {
    "FC_IND_E": "ind", "FC_TRA_ROAD_E": "tra", "FC_TRA_PIPE_E": "tra",
    "FC_TRA_NSP_E": "tra", "FC_TRA_RAIL_E": "ras", "FC_TRA_DAVI_E": "avi",
    "INTAVI": "avi", "FC_TRA_DNAVI_E": "wati", "INTMARB": "wati",
    "FC_OTH_HH_E": "res", "FC_OTH_CP_E": "res", "FC_OTH_NSP_E": "res",
    "FC_OTH_AF_E": "agr", "FC_OTH_FISH_E": "agr", "FC_NE": "neind",
}


def _pair_rows(values: dict[tuple[str, str], float], ct: str, source: str) -> list[tuple]:
    return [(ct, f"{c}>{s}", v, source) for (c, s), v in values.items() if abs(v) > 1e-9]


def fec_eurostat(path: Path, countries: list[str], year: int = 2024) -> pd.DataFrame:
    raw = pd.read_csv(path, sep="\t")
    keys = raw.iloc[:, 0].str.split(",", expand=True)
    keys.columns = ["freq", "nrg_bal", "siec", "unit", "geo"]
    values = pd.to_numeric(raw[f"{year} "].astype(str).str.strip().str.split(" ").str[0],
                           errors="coerce")
    d = keys.assign(value=values)
    d["geo"] = d.geo.replace(TO_MODEL)
    d = d.loc[d.geo.isin(countries) & d.nrg_bal.isin(list(BAL_SECTOR))
              & d.siec.isin(list(SIEC_CARRIER) + ["TOTAL"])]
    rows, residuals = [], {}
    for ct, g in d.groupby("geo"):
        g = g.fillna({"value": 0.0})
        total = g.loc[g.siec == "TOTAL"].groupby("nrg_bal").value.sum().sum()
        g = g.loc[g.siec != "TOTAL"]
        g = g.assign(carrier=g.siec.map(SIEC_CARRIER), sector=g.nrg_bal.map(BAL_SECTOR))
        # electricity of road transport: battery electric vehicles (pypsa2html bev_fe)
        g.loc[(g.siec == "E7000") & (g.nrg_bal == "FC_TRA_ROAD_E"), "carrier"] = "bev_fe"
        matrix = (g.groupby(["carrier", "sector"]).value.sum() / 1e3).to_dict()
        residuals[ct] = (total - g.value.sum()) / 1e3
        rows += _pair_rows(matrix, ct, SRC_FEC["eurostat"])
    for ct, r in residuals.items():
        if abs(r) > 0.5:
            logger.warning("Eurostat %s: %.2f TWh of TOTAL in no mapped carrier", ct, r)
    return pd.DataFrame(rows, columns=["node", "row", "value", "source"])


#: DUKES 1.1 columns -> carrier, and the net / gross calorific value ratio applied
#: (DUKES Annex A: net about 5 % below gross for solid and liquid fuels, 10 % for gases)
DUKES_COLUMNS = {
    "Coal": ("cms_fe", 0.95), "Manufactured fuel": ("cms_fe", 0.95),
    "Petroleum products": ("pet_fe", 0.95), "Natural gas": ("gaz_fe", 0.90),
    "Bioenergy & waste": ("enc_fe", 0.95), "Electricity": ("elc_fe", 1.0),
    "Heat sold": ("vap_fe", 1.0),
}
DUKES_SECTORS = {
    "Industry": "ind", "Air": "avi", "Rail": "ras", "Road": "tra",
    "National navigation": "wati", "Pipelines": "tra", "Domestic": "res",
    "Public administration": "res", "Commercial": "res", "Agriculture": "agr",
    "Miscellaneous": "res", "Non energy use": "neind",
}


def fec_dukes(path: Path, year: int = 2024) -> pd.DataFrame:
    d = pd.read_excel(path, sheet_name=str(year), header=None)
    header = d.index[d.iloc[:, 0].astype(str) == "Column1"][0]
    d.columns = [str(c).split(" [")[0] for c in d.iloc[header]]
    d = d.iloc[header + 1:].set_index("Column1")
    labels = list(d.index.astype(str))
    start = labels.index("Final consumption")
    matrix: dict[tuple[str, str], float] = {}

    def add(label, sector, row):
        for column, (carrier, ncv) in DUKES_COLUMNS.items():
            value = float(pd.to_numeric(row[column], errors="coerce") or 0.0)
            c = carrier
            if column == "Bioenergy & waste" and sector in ("tra", "avi", "wati"):
                c = "pet_fe"  # liquid biofuels
            if column == "Electricity" and label == "Road":
                c = "bev_fe"
            matrix[(c, sector)] = matrix.get((c, sector), 0.0) + value * ncv * TWH_PER_KTOE

    for i in range(start + 1, len(labels)):
        label = labels[i].split(" [")[0]
        if label in DUKES_SECTORS:
            add(label, DUKES_SECTORS[label], d.iloc[i])
    bunkers = d.loc[[lab for lab in d.index if str(lab).startswith("Marine bunkers")]]
    if len(bunkers):
        value = -float(pd.to_numeric(bunkers["Petroleum products"].iloc[0]))
        matrix[("pet_fe", "wati")] = matrix.get(("pet_fe", "wati"), 0.0) + (
            value * 0.95 * TWH_PER_KTOE
        )
    return pd.DataFrame(_pair_rows(matrix, "GB", SRC_FEC["dukes"]),
                        columns=["node", "row", "value", "source"])


def fec_bfe(path: Path, year: int = 2024) -> pd.DataFrame:
    """BFE T17 (TJ): carrier x consumer group; the statistical difference is agriculture."""
    d = pd.read_excel(path, sheet_name="T17", header=None)
    groups = {"Haushalte": "res", "Industrie": "ind", "Dienstleistungen": "res",
              "Verkehr": "tra", "Statistische Differenz": "agr"}
    columns = {}
    for j in range(d.shape[1]):
        head = str(d.iat[3, j])
        for name, sector in groups.items():
            if head.startswith(name):
                # the year columns follow the group heading
                for k in range(j, min(j + 3, d.shape[1])):
                    if str(d.iat[5, k]).split(".")[0] == str(year):
                        columns[name] = k
    label = d.iloc[:, 0].astype(str).str.replace(r"\d+$", "", regex=True).str.strip()

    def value(row_label, group):
        rows = d.index[label == row_label]
        if not len(rows) or group not in columns:
            return 0.0
        v = pd.to_numeric(d.iat[rows[0], columns[group]], errors="coerce")
        return 0.0 if pd.isna(v) else float(v) * TWH_PER_TJ

    matrix: dict[tuple[str, str], float] = {}

    def add(carrier, sector, v):
        matrix[(carrier, sector)] = matrix.get((carrier, sector), 0.0) + v

    for group, sector in groups.items():
        if group == "Verkehr":
            add("pet_fe", "tra", value("Benzin", group) + value("Diesel", group))
            add("pet_fe", "avi", value("Flugtreibstoffe", group))
            rail, road = value("Bahnen", group), value("Strasse", group)
            add("elc_fe", "ras", rail)
            add("bev_fe", "tra", road)
            add("elc_fe", "tra", value("Elektrizität", group) - rail - road)
            add("gaz_fe", "tra", value("Gas", group))
            # liquid renewable fuels and biogas in transport
            add("pet_fe", "tra", value("Übrige erneuerbare Energien", group))
            continue
        add("pet_fe", sector, value("Heizöl extra-leicht", group))
        add("elc_fe", sector, value("Elektrizität", group))
        add("gaz_fe", sector, value("Gas", group))
        add("cms_fe", sector, value("Kohle", group))
        add("enc_fe", sector, value("Holzenergie", group) + value("Industrieabfälle", group))
        add("vap_fe", sector, value("Fernwärme", group))
        # ambient heat (heat pumps), solar heat, biogas: mostly ambient heat
        add("pac_fe", sector, value("Übrige erneuerbare Energien", group))
    return pd.DataFrame(_pair_rows(matrix, "CH", SRC_FEC["bfe"]),
                        columns=["node", "row", "value", "source"])


# ---------------------------------------------------------------------------
# CO2 by sector (Mt)
# ---------------------------------------------------------------------------
#: pypsa2html GHG sector -> CRF codes. Aviation and navigation: domestic + international
#: bunkers (PyPSA-Eur's aviation and shipping cover both); 1A5 and fugitive 1B with
#: buildings and the energy sector. Only the sectors the model carries (no CRF 3-5).
CRF_SECTOR = {
    "elc_vap_ghg": ["CRF1A1A"],
    "ens_ghg": ["CRF1A1B", "CRF1A1C", "CRF1B"],
    "ind_ghg": ["CRF1A2"],
    "tra_ghg": ["CRF1A3B", "CRF1A3C", "CRF1A3E"],
    "avi_ghg": ["CRF1A3A", "CRF1D1A"],
    "wati_ghg": ["CRF1A3D", "CRF1D1B"],
    "res_ghg": ["CRF1A4A", "CRF1A4B", "CRF1A5"],
    "agr_ghg": ["CRF1A4C"],
    "indnes_ghg": ["CRF2"],
}
UK_ROWS = {
    "CRF1D1A": "CRF1D1A (memo, UK_by_source only)",
    "CRF1D1B": "CRF1D1B (memo, UK_by_source only)",
}


# ---------------------------------------------------------------------------
# renewable share in gross final energy consumption
# ---------------------------------------------------------------------------
SRC_RES = ("renewable share 2025: Eurostat nrg_ind_ren (SHARES, RED as amended by "
           "(EU) 2023/2413), provisional, extracted 2026-12-02")


def res_share_rows(path: Path, countries: list[str], groups: dict[str, list[str]],
                   year: int = 2025) -> pd.DataFrame:
    """Renewable shares [%] of the countries in Eurostat's SHARES results: overall
    (``REN``, row ``overall``) and electricity (``REN_ELC``, row ``electricity``), and
    the EU-27 values on the ``EU`` group (a share does not sum over countries; GB and
    CH are not in SHARES)."""
    raw = pd.read_csv(path, sep="\t", engine="python")
    keys = raw.iloc[:, 0].str.split(",", expand=True)
    keys.columns = ["freq", "nrg_bal", "unit", "geo"]
    column = next(c for c in raw.columns if c.strip() == str(year))
    values = pd.to_numeric(raw[column].astype(str).str.strip().str.split(" ").str[0],
                           errors="coerce")
    d = keys.assign(value=values)
    rows = {"REN": "overall", "REN_ELC": "electricity"}
    d = d.loc[d.nrg_bal.isin(list(rows)) & (d.unit == "PC") & d.value.notna()]
    d["geo"] = d.geo.replace({**TO_MODEL, "EU27_2020": "EU"})
    wanted = set(countries) | ({"EU"} if "EU" in groups else set())
    d = d.loc[d.geo.isin(wanted)]
    return pd.DataFrame({"node": d.geo, "table": "indicator.res_share",
                         "row": d.nrg_bal.map(rows),
                         "value": d.value, "unit": "%", "source": SRC_RES})


def co2_rows(inventory: Path, uk: Path, countries: list[str], year: int = 2024) -> pd.DataFrame:
    d = pd.read_csv(inventory, low_memory=False)
    d = d.loc[(d.airpol == "CO2") & (d.unit == "MIO_T") & (d.TIME_PERIOD == year)]
    d = d.assign(geo=d.geo.replace(TO_MODEL))
    rows = []
    for ct, g in d.loc[d.geo.isin(countries)].groupby("geo"):
        crf = g.set_index("src_crf").OBS_VALUE
        for sector, codes in CRF_SECTOR.items():
            rows.append((ct, sector, float(crf.reindex(codes).fillna(0.0).sum()),
                         SRC_CO2["eurostat"]))
    if "GB" in countries:
        u = pd.read_csv(uk, index_col=0)["UK_only_Mt"]
        for sector, codes in CRF_SECTOR.items():
            value = sum(float(u.get(UK_ROWS.get(c, c), 0.0) or 0.0) for c in codes)
            rows.append(("GB", sector, value, SRC_CO2["uk"]))
    out = pd.DataFrame(rows, columns=["node", "row", "value", "source"])
    return out.loc[out.value.abs() > 1e-9]


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# supply region of the import caps (pypsa2html "supply" page, table supply.region)
# ---------------------------------------------------------------------------
SUPPLY_TABLE = "supply.region"
#: Eurostat geo / partner code of a model country code
EUROSTAT_GEO = {"GR": "EL", "GB": "UK"}
#: Eurostat natural gas: net = 0.9 x gross calorific value (Eurostat energy balance
#: methodology; the model and nrg_bal_c count NCV)
GAS_NCV_PER_GCV = 0.9
#: molecule vector -> (nrg_bal_c siec codes, partner table, partner siec codes); the
#: partner tables (tonnes) give only the shares of each partner in a country's imports
#: and exports, applied to the balance's GWh. Biogas has no partner statistic and is
#: hardly traded: domestic production only.
SUPPLY_VECTORS = {
    "oil": (["O4000XBIO"], "oil", ["O4000XBIO"]),
    "coal": (["C0000X0350-0370"], "sff", ["C0000X0350-0370"]),
    "solid biomass": (["R5110-5150_W6000RI"], "bio", ["R5111"]),
    "bioliquids": (["R5210P", "R5220P", "R5230P", "R5290"], "bio",
                   ["R5210P", "R5220P", "R5230P", "R5290"]),
    "biogas": (["R5300"], None, []),
}
#: vectors on one EU-wide market in the model (pypsa2html: net annual pool flows of the
#: outside countries): booked as the model trades them (:func:`_market_rule`), not as
#: Eurostat's gross crossings by partner
NET_PER_PARTNER = {"oil", "coal"}


def _balance_of(data_dir: Path, bal_all: pd.DataFrame, geo: str, vector: str,
                year: int) -> tuple[float, float, float]:
    """(production, imports, exports) [TWh] of ``vector`` in ``geo`` in ``year``: its
    national balance (:data:`NATIONAL`) or Eurostat's (``bal_all``: that year)."""
    if geo in NATIONAL:
        return NATIONAL[geo](data_dir, year).get(vector, (0.0, 0.0, 0.0))
    siecs = SUPPLY_VECTORS[vector][0]
    b = bal_all.loc[(bal_all.geo == geo) & bal_all.siec.isin(siecs)]
    b = b.groupby("nrg_bal").value.sum() / 1e3
    return tuple(float(b.get(f, 0.0)) for f in ("PPRD", "IMP", "EXP"))


def export_share_to(data_dir: Path, geos: list[str], partner: str, vector: str,
                    years: list[str]) -> float:
    """Share of ``partner``'s exports of ``vector`` that goes to the region ``geos``,
    over ``years``: its own declarations (Eurostat ``nrg_te_*``, tonnes) when it reports
    them (NO), else the mirror (GB, CH): what the region's countries declare importing
    from it (their balance imports x its tonne share in their ``nrg_ti_*``) / its total
    exports (national balance)."""
    trade = data_dir / "eurostat_trade"
    _, table, psiecs = SUPPLY_VECTORS[vector]
    te = read_eurostat(trade / f"nrg_te_{table}.tsv", years)
    own = te.loc[(te.geo == partner) & te.siec.isin(psiecs) & (te.unit == "THS_T")]
    if not own.empty:
        by = own.groupby("partner").value.sum()
        return float(by.reindex(geos).fillna(0.0).sum() / by["TOTAL"])
    sent = total = 0.0
    for year in years:
        bal = read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", [year])
        bal = bal.loc[(bal.unit == "GWH") & bal.geo.isin(geos) & (bal.nrg_bal == "IMP")
                      & bal.siec.isin(SUPPLY_VECTORS[vector][0])]
        energy = bal.groupby("geo").value.sum() / 1e3
        ti = read_eurostat(trade / f"nrg_ti_{table}.tsv", [year])
        ti = ti.loc[ti.siec.isin(psiecs) & ti.geo.isin(geos) & (ti.unit == "THS_T")]
        ti = ti.groupby(["geo", "partner"], as_index=False).value.sum()
        with_p, tot = _partner_values(ti, partner)
        sent += float((energy * (with_p / tot.where(tot > 0))).dropna().sum())
        total += _balance_of(data_dir, bal, partner, vector, int(year))[2]
    return min(sent / total, 1.0) if total > 0 else 0.0


def _market_rule(rows: dict[str, float], vector: str, data_dir: Path,
                 bal_all: pd.DataFrame, geos: list[str], modelled: set[str],
                 node: str) -> None:
    """Book a vector of the model's one EU-wide market (oil, coal) as the model trades
    it (user, 2026-12-10, security view): each modelled country outside the region
    covers its own use first and only its surplus reaches the region. Inflow from
    modelled regions = sum over them of surplus (net exports with every partner, 2024;
    0 for a net importer) x the share of its exports going to the region
    (:func:`export_share_to`, 2024); the rest of the region's net need (imports -
    exports, every partner) comes from outside the model; nothing is exported to the
    modelled countries or to the world (net annual quantities on a single bus).
    Domestic supply and net imports, hence self-sufficiency, are unchanged."""
    key = lambda m: f"molecules {m}|{vector}"  # noqa: E731
    need = (rows.get(key("imports"), 0.0) - rows.get(key("exports"), 0.0)
            - rows.get(key("exports to non-modelled countries"), 0.0))
    inflow = 0.0
    for m in sorted(modelled):
        _, imp, exp = _balance_of(data_dir, bal_all, m, vector, 2024)
        surplus = max(0.0, exp - imp)
        share = export_share_to(data_dir, geos, m, vector, ["2024"]) if surplus else 0.0
        if surplus:
            logger.info("%s %s: %s surplus %.1f TWh x share to the region %.3f = %.1f",
                        node, vector, m, surplus, share, surplus * share)
        inflow += surplus * share
    world = need - inflow
    if world < 0:
        logger.warning("%s %s: surplus of the modelled countries above the region's net "
                       "need (%.1f TWh): world imports set to 0", node, vector, world)
        world = 0.0
    rows[key("imports from modelled regions")] = inflow
    rows[key("imports from outside the model")] = world
    rows[key("imports")] = inflow + world
    rows[key("exports")] = 0.0
    rows[key("exports to non-modelled countries")] = 0.0


SRC_SUPPLY = {
    "balance": "molecules 2024 (oil, coal, solid biomass, bioliquids, biogas): Eurostat "
               "nrg_bal_c (primary production, imports, exports; served 2026-12-09)",
    "partners": "split by partner (modelled GB / NO / CH, other countries): Eurostat "
                "nrg_ti_* / nrg_te_* 2024 shares (bio, eh); oil and coal as the "
                "model's single market trades them (market rule): surplus of each "
                "modelled country (net exports, its balance) x the share of its exports "
                "going to the region, the rest of the net need from outside the model",
    "gas": "natural gas 2025: Eurostat monthly nrg_cb_gasm (indigenous production), "
           "nrg_ti_gasm / nrg_te_gasm (imports / exports by partner), TJ GCV x 0.9",
    "electricity": "electricity 2025: Eurostat monthly nrg_cb_pem (net generation) and "
                   "nrg_cb_em (imports, exports), split by partner with nrg_ti_eh / "
                   "nrg_te_eh 2024",
}


def read_eurostat(path: Path, periods: list[str]) -> pd.DataFrame:
    """Eurostat TSV -> key columns + one ``value`` summed over ``periods`` (':' and
    flags read as missing; a key with every period missing is dropped)."""
    raw = pd.read_csv(path, sep="\t", dtype=str)
    first = raw.columns[0]
    keys = raw[first].str.split(",", expand=True)
    keys.columns = first.split("\\")[0].split(",")
    cols = [c for c in raw.columns[1:] if c.strip() in periods]
    if len(cols) != len(periods):
        raise ValueError(f"{path.name}: periods {sorted(set(periods) - {c.strip() for c in cols})} missing")
    vals = raw[cols].apply(lambda c: pd.to_numeric(
        c.str.strip().str.split(" ").str[0], errors="coerce"))
    out = keys.assign(value=vals.sum(axis=1, min_count=1), n=vals.notna().sum(axis=1))
    return out.loc[out.value.notna()]


def _partner_split(table: pd.DataFrame, geos: list[str], modelled: set[str],
                   inside: set[str]) -> pd.DataFrame:
    """Per geo: total, from modelled regions, from other countries outside the region
    (= total - inside - modelled; the partner list also holds residual codes)."""
    t = table.loc[table.geo.isin(geos)]
    total = t.loc[t.partner == "TOTAL"].groupby("geo").value.sum()
    mod = t.loc[t.partner.isin(modelled)].groupby("geo").value.sum()
    ins = t.loc[t.partner.isin(inside)].groupby("geo").value.sum()
    out = pd.DataFrame({"total": total}).reindex(geos).fillna(0.0)
    out["modelled"] = mod.reindex(out.index).fillna(0.0)
    out["world"] = (out.total - out.modelled - ins.reindex(out.index).fillna(0.0)).clip(lower=0)
    return out


def _shares(split: pd.DataFrame) -> pd.DataFrame:
    tot = split.total.where(split.total > 0)
    return pd.DataFrame({"modelled": split.modelled / tot,
                         "world": split.world / tot}).fillna(0.0)


# Countries outside Eurostat's balances (GB since 2020, CH): national balances,
# split by partner with the trade the reporting countries declare with them (mirror)
#: DUKES 6.1 column -> molecule vector (renewable and non-renewable waste left out,
#: as municipal waste in the model; heat and electricity sources are not molecules)
DUKES_BIO = {
    "Waste wood": "solid biomass", "Wood": "solid biomass", "Plant biomass": "solid biomass",
    "Animal biomass": "solid biomass", "Anaerobic digestion": "biogas",
    "Sewage gas": "biogas", "Landfill gas": "biogas", "Liquid biofuels": "bioliquids",
}
#: DUKES 1.1 column -> (molecule vector, net / gross calorific value)
DUKES_SUPPLY = {
    "Primary oils": ("oil", 0.95), "Petroleum products": ("oil", 0.95),
    "Coal": ("coal", 0.95), "Manufactured fuel": ("coal", 0.95),
    "Natural gas": ("gas", GAS_NCV_PER_GCV),
}
NCV_BIO = {"solid biomass": 0.95, "biogas": GAS_NCV_PER_GCV, "bioliquids": 0.95}
#: BFE carrier -> molecule vector. "Uebrige erneuerbare Energien" mixes ambient heat,
#: solar heat, biogas and biofuels: only its imports and exports (biofuels) are taken
BFE_SUPPLY = {"Rohöl": "oil", "Erdölprodukte": "oil", "Gas": "gas", "Kohle": "coal",
              "Holzenergie": "solid biomass", "Uebrige erneuerbare Energien": "bioliquids"}
BFE_ELECTRICITY = ("Energieumwandlung - Wasserkraftwerke", "Energieumwandlung - Kernkraftwerke",
                   "Energieumwandlung - konventionell-thermische Kraft-, Fernheiz- und "
                   "Fernheizkraftwerke", "Energieumwandlung - Diverse Erneuerbare")
SRC_NATIONAL = {
    "UK": "GB: DESNZ DUKES 2026 tables 1.1 (oil, coal 2024; gas, electricity 2025) and "
          "6.1 (bioenergy 2024), ktoe GCV x 0.95 (gas 0.9); split by partner with the "
          "reporting countries' trade with GB (Eurostat nrg_te_* / nrg_ti_*); electricity "
          "trade all with modelled countries",
    "CH": "CH: BFE Gesamtenergiestatistik, ogd115_gest_bilanz (2024; gas, electricity "
          "2025); bioliquids = imports and exports of other renewables; split by partner "
          "with the reporting countries' trade with CH (Eurostat nrg_te_* / nrg_ti_*); "
          "electricity trade all with modelled countries",
}


def _dukes_sheet(path: Path, year: int) -> pd.DataFrame:
    d = pd.read_excel(path, sheet_name=str(year), header=None)
    first = d.iloc[:, 0].astype(str)
    header = d.index[first.isin(["Column1", str(year)])][0]
    d.columns = [str(c).split(" [")[0].split("\n")[0] for c in d.iloc[header]]
    d = d.iloc[header + 1:]
    d.index = [str(x).split(" [")[0].strip() for x in d.iloc[:, 0]]
    d = d.loc[~d.index.duplicated()]  # first occurrence: the supply and transformation rows
    return d.iloc[:, 1:].apply(pd.to_numeric, errors="coerce").fillna(0.0)


def national_uk(data_dir: Path, year: int) -> dict[str, tuple[float, float, float]]:
    """GB ``vector -> (production, imports, exports)`` [TWh NCV] of DUKES ``year``
    (electricity: generation = thermal output + wind, solar and hydro)."""
    out: dict[str, list[float]] = {}

    def add(vector, row, factor):
        acc = out.setdefault(vector, [0.0, 0.0, 0.0])
        for i, label in enumerate(("Production", "Imports", "Exports")):
            acc[i] += abs(float(row[label])) * factor * TWH_PER_KTOE

    b = _dukes_sheet(data_dir / "dukes" / "DUKES_1.1.xlsx", year).T
    for column, (vector, ncv) in DUKES_SUPPLY.items():
        add(vector, b.loc[column], ncv)
    r = _dukes_sheet(data_dir / "dukes" / "DUKES_6.1.xlsx", year).T
    for column, vector in DUKES_BIO.items():
        add(vector, r.loc[column], NCV_BIO[vector])
    el = b.loc["Electricity"]
    generation = el["Electricity generation"] - b.loc["Primary electricity", "Transfers"]
    out["electricity"] = [float(generation) * TWH_PER_KTOE,
                          abs(float(el["Imports"])) * TWH_PER_KTOE,
                          abs(float(el["Exports"])) * TWH_PER_KTOE]
    return {k: tuple(v) for k, v in out.items()}


def national_ch(data_dir: Path, year: int) -> dict[str, tuple[float, float, float]]:
    """CH ``vector -> (production, imports, exports)`` [TWh] of the BFE balance ``year``."""
    d = pd.read_csv(data_dir / "bfe" / "ogd115_gest_bilanz.csv")
    d = d.loc[d.Jahr == year].pivot_table(index="Energietraeger", columns="Rubrik",
                                          values="TJ", aggfunc="sum").fillna(0.0)
    out: dict[str, list[float]] = {}
    for carrier, vector in BFE_SUPPLY.items():
        acc = out.setdefault(vector, [0.0, 0.0, 0.0])
        row = d.loc[carrier]
        if carrier != "Uebrige erneuerbare Energien":
            acc[0] += row.get("Inlandproduktion", 0.0) * TWH_PER_TJ
        acc[1] += abs(row.get("Import", 0.0)) * TWH_PER_TJ
        acc[2] += abs(row.get("Export", 0.0)) * TWH_PER_TJ
    el = d.loc["Elektrizität"]
    out["electricity"] = [sum(el.get(c, 0.0) for c in BFE_ELECTRICITY) * TWH_PER_TJ,
                          abs(el.get("Import", 0.0)) * TWH_PER_TJ,
                          abs(el.get("Export", 0.0)) * TWH_PER_TJ]
    return {k: tuple(v) for k, v in out.items()}


#: Eurostat code of a non-reporting country -> its national balance
NATIONAL = {"UK": national_uk, "CH": national_ch}


def _partner_values(table: pd.DataFrame, partner: str) -> tuple[pd.Series, pd.Series]:
    """Per reporting geo: value with ``partner`` and total (same unit)."""
    with_partner = table.loc[table.partner == partner].groupby("geo").value.sum()
    total = table.loc[table.partner == "TOTAL"].groupby("geo").value.sum()
    return with_partner, total


def _mirror_split(total: float, by_geo: pd.Series, inside: set[str],
                  modelled: set[str]) -> dict[str, float]:
    """Trade ``total`` of a non-reporting country split into the parts with the region
    (left out), the modelled countries and the rest of the world, from what the
    reporting countries declare with it (``by_geo``, same unit as ``total``)."""
    ins = float(by_geo.reindex(sorted(inside)).fillna(0.0).sum())
    mod = float(by_geo.reindex(sorted(modelled)).fillna(0.0).sum())
    if ins + mod > total > 0:  # mirror above the national total: scale it down
        ins, mod = ins * total / (ins + mod), mod * total / (ins + mod)
    return {"modelled": mod, "world": max(total - ins - mod, 0.0)}


def supply_rows(data_dir: Path, region: list[str], modelled: list[str],
                node: str = "EU") -> pd.DataFrame:
    """Statistics of one supply region of the import caps (``region``: its model
    country codes; ``modelled``: the run's other countries), rows of
    :data:`SUPPLY_TABLE` in TWh/year: ``<kind> domestic``, ``<kind> imports``,
    ``<kind> imports from modelled regions``, ``<kind> imports from outside the
    model``, ``<kind> exports``, ``<kind> exports to non-modelled countries`` (kind
    electricity or molecules) and the molecule rows per vector
    (``molecules <measure>|<vector>``). Imports and exports are those with countries
    outside the region; "exports" are those to the modelled countries, as in the
    model."""
    trade = data_dir / "eurostat_trade"
    geos = [EUROSTAT_GEO.get(c, c) for c in region]
    inside = set(geos)
    mod = {EUROSTAT_GEO.get(c, c) for c in modelled}
    rows: dict[str, float] = {}
    national = {g: (NATIONAL[g](data_dir, 2024), NATIONAL[g](data_dir, YEAR))
                for g in geos if g in NATIONAL}
    if national:
        logger.info("%s: national balances of %s (not in Eurostat)", node, sorted(national))

    def put(kind, measure, vector, value):
        key = f"{kind} {measure}" + (f"|{vector}" if vector else "")
        rows[key] = rows.get(key, 0.0) + float(value)

    def book(kind, vector, domestic, imp_split, exp_split):
        put(kind, "domestic", vector, domestic)
        put(kind, "imports from modelled regions", vector, imp_split["modelled"])
        put(kind, "imports from outside the model", vector, imp_split["world"])
        put(kind, "imports", vector, imp_split["modelled"] + imp_split["world"])
        put(kind, "exports", vector, exp_split["modelled"])
        put(kind, "exports to non-modelled countries", vector, exp_split["world"])

    # molecules of the 2024 balance, split with the 2024 partner shares
    bal_all = read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", ["2024"])
    bal_all = bal_all.loc[bal_all.unit == "GWH"]
    bal = bal_all.loc[bal_all.geo.isin(geos)]
    partners = {}
    for vector, (siecs, table, psiecs) in SUPPLY_VECTORS.items():
        b = bal.loc[bal.siec.isin(siecs)].groupby(["nrg_bal", "geo"]).value.sum()
        get = lambda flow: b.get(flow, pd.Series(dtype=float)).reindex(geos).fillna(0.0)  # noqa: E731
        domestic = get("PPRD").sum() / 1e3
        imp = {"modelled": 0.0, "world": 0.0}
        exp = {"modelled": 0.0, "world": 0.0}
        if table:
            for flow, direction, acc in (("IMP", "ti", imp), ("EXP", "te", exp)):
                key = (direction, table)
                if key not in partners:
                    partners[key] = read_eurostat(trade / f"nrg_{direction}_{table}.tsv", ["2024"])
                pt = partners[key]
                pt = pt.loc[pt.siec.isin(psiecs)].groupby(["geo", "partner"], as_index=False).value.sum()
                sh = _shares(_partner_split(pt, geos, mod, inside))
                for part in ("modelled", "world"):
                    acc[part] = float((get(flow) * sh[part]).sum()) / 1e3
        book("molecules", vector, domestic, imp, exp)
        for g, (balance, _) in national.items():
            dom, imp_total, exp_total = balance.get(vector, (0.0, 0.0, 0.0))
            splits = []
            for total, direction, flow in ((imp_total, "te", "EXP"), (exp_total, "ti", "IMP")):
                if not table:  # no partner statistic: all with the rest of the world
                    splits.append({"modelled": 0.0, "world": total})
                    continue
                key = (direction, table)
                if key not in partners:
                    partners[key] = read_eurostat(trade / f"nrg_{direction}_{table}.tsv", ["2024"])
                pt = partners[key]
                pt = pt.loc[pt.siec.isin(psiecs)].groupby(["geo", "partner"], as_index=False).value.sum()
                with_g, tot = _partner_values(pt, g)
                ball = bal_all.loc[bal_all.siec.isin(siecs) & (bal_all.nrg_bal == flow)]
                energy = ball.groupby("geo").value.sum() / 1e3  # TWh of each reporter
                by_geo = (energy * (with_g / tot.where(tot > 0))).dropna()
                splits.append(_mirror_split(total, by_geo, inside - {g}, mod))
            book("molecules", vector, dom, *splits)

    # natural gas 2025 (monthly, TJ GCV, by partner)
    months = [f"2025-{m:02d}" for m in range(1, 13)]
    cb = read_eurostat(trade / "nrg_cb_gasm.tsv", months)
    cb = cb.loc[(cb.unit == "TJ_GCV") & (cb.siec == "G3000") & cb.geo.isin(geos)]
    twh = GAS_NCV_PER_GCV / 3600
    split = {}
    for direction in ("ti", "te"):
        t = read_eurostat(trade / f"nrg_{direction}_gasm.tsv", months)
        t = t.loc[(t.unit == "TJ_GCV") & (t.siec == "G3000")]
        incomplete = sorted(t.loc[t.geo.isin(geos) & (t.partner == "TOTAL") & (t.n < 12)].geo)
        if incomplete:
            logger.warning("gas %s 2025: months missing for %s", direction, incomplete)
        sp = _partner_split(t, geos, mod, inside)
        split[direction] = {"modelled": sp.modelled.sum() * twh, "world": sp.world.sum() * twh}
    book("molecules", "gas", cb.loc[cb.nrg_bal == "IPRD"].value.sum() * twh,
         split["ti"], split["te"])
    for g, (_, balance) in national.items():  # gas of the national balance 2025
        dom, imp_total, exp_total = balance["gas"]
        splits = []
        for total, direction in ((imp_total, "te"), (exp_total, "ti")):
            t = read_eurostat(trade / f"nrg_{direction}_gasm.tsv", months)
            t = t.loc[(t.unit == "TJ_GCV") & (t.siec == "G3000")]
            with_g, _ = _partner_values(t, g)
            splits.append(_mirror_split(total, with_g * twh, inside - {g}, mod))
        book("molecules", "gas", dom, *splits)

    # electricity 2025 (monthly, GWh), split with the 2024 partner shares
    pem = read_eurostat(data_dir / "eurostat_monthly" / "nrg_cb_pem.tsv", months)
    pem = pem.loc[(pem.siec == "TOTAL") & (pem.unit == "GWH") & pem.geo.isin(geos)]
    em = read_eurostat(data_dir / "eurostat_monthly" / "nrg_cb_em.tsv", months)
    em = em.loc[(em.siec == "E7000") & (em.unit == "GWH") & em.geo.isin(geos)]
    missing = sorted(set(geos) - set(pem.geo) - set(national))
    if missing:
        logger.warning("electricity 2025: no net generation for %s", missing)
    el = {}
    for flow, direction in (("IMP", "ti"), ("EXP", "te")):
        values = em.loc[em.nrg_bal == flow].groupby("geo").value.sum().reindex(geos).fillna(0.0)
        pt = read_eurostat(trade / f"nrg_{direction}_eh.tsv", ["2024"])
        pt = pt.loc[(pt.siec == "E7000") & (pt.unit == "GWH")]
        sh = _shares(_partner_split(pt, geos, mod, inside))
        el[direction] = {k: float((values * sh[k]).sum()) / 1e3 for k in ("modelled", "world")}
    book("electricity", None, pem.value.sum() / 1e3, el["ti"], el["te"])
    for g, (_, b2025) in national.items():
        # every interconnector of GB and CH links a modelled country (the reporters'
        # mirror misses some flows, e.g. DE-CH): no trade with the rest of the world;
        # the 2024 mirror only splits the region from the other modelled countries
        dom, imp_total, exp_total = b2025["electricity"]
        splits = []
        for total, direction in ((imp_total, "te"), (exp_total, "ti")):
            pt = read_eurostat(trade / f"nrg_{direction}_eh.tsv", ["2024"])
            pt = pt.loc[(pt.siec == "E7000") & (pt.unit == "GWH")]
            with_g, _ = _partner_values(pt, g)
            ins = float(with_g.reindex(sorted(inside - {g})).fillna(0.0).sum())
            out = float(with_g.reindex(sorted(mod)).fillna(0.0).sum())
            share = out / (ins + out) if ins + out > 0 else 0.0
            splits.append({"modelled": total * share, "world": 0.0})
        book("electricity", None, dom, *splits)

    for vector in sorted(NET_PER_PARTNER):
        _market_rule(rows, vector, data_dir, bal_all, geos, mod, node)

    for kind in ("molecules",):
        for measure in ("domestic", "imports", "imports from modelled regions",
                        "imports from outside the model", "exports",
                        "exports to non-modelled countries"):
            rows[f"{kind} {measure}"] = sum(
                v for k, v in rows.items() if k.startswith(f"{kind} {measure}|"))
    source = " | ".join([*SRC_SUPPLY.values(), *(SRC_NATIONAL[g] for g in national)])
    return pd.DataFrame([
        {"node": node, "table": SUPPLY_TABLE, "row": k, "value": v, "unit": "TWh/year",
         "source": source}
        for k, v in rows.items()
    ])


#: pypsa2html's name of the whole modelled area (extract.supply_limits.EUROPE)
EUROPE_NODE = "Europe"
#: source of the primary-energy rows
SRC_PRIMARY = ("primary energy 2024: Eurostat nrg_bal_c, all products (TOTAL: primary "
               "production incl. ambient heat of heat pumps, imports, exports; served "
               "2026-12-09); self-sufficiency = production / (production + net imports), "
               "the counterpart of Eurostat's energy dependence without stock changes")


def primary_rows(data_dir: Path, region: list[str], node: str) -> pd.DataFrame:
    """Rows ``primary domestic`` / ``primary imports`` / ``primary exports`` [TWh/year]
    of a supply region: Eurostat ``nrg_bal_c`` TOTAL 2024 summed over its countries
    (trade inside the region counted on both sides, so only the net import is
    meaningful: pypsa2html uses only the ratio). Empty when a country is not in
    Eurostat's balances (GB, CH)."""
    geos = [EUROSTAT_GEO.get(c, c) for c in region]
    bal = read_eurostat(data_dir / "eurostat_trade" / "nrg_bal_c_pprd_imp_exp.tsv", ["2024"])
    bal = bal.loc[(bal.unit == "GWH") & (bal.siec == "TOTAL") & bal.geo.isin(geos)]
    if set(bal.geo) != set(geos):
        logger.info("%s: no primary-energy statistics (not in nrg_bal_c: %s)", node,
                    sorted(set(geos) - set(bal.geo)))
        return pd.DataFrame()
    total = bal.groupby("nrg_bal").value.sum() / 1e3
    return pd.DataFrame([
        {"node": node, "table": SUPPLY_TABLE, "row": f"primary {measure}",
         "value": float(total.get(code, 0.0)), "unit": "TWh/year", "source": SRC_PRIMARY}
        for measure, code in (("domestic", "PPRD"), ("imports", "IMP"), ("exports", "EXP"))
    ])


def supply_table(groups, loc_country, countries, data_dir: Path) -> pd.DataFrame:
    """:func:`supply_rows` of the EU region (the report's EU group, else every
    country), the run's other countries being the modelled regions, and of the whole
    modelled area (node :data:`EUROPE_NODE`) when the EU region is smaller."""
    eu = sorted({loc_country[m] for m in groups.get("EU", []) if m in loc_country})
    region = eu or countries
    node = "EU" if eu else "ALL"
    parts = [supply_rows(data_dir, region, [c for c in countries if c not in region], node),
             primary_rows(data_dir, region, node)]
    if set(region) != set(countries):
        parts.append(supply_rows(data_dir, countries, [], EUROPE_NODE))
        parts.append(primary_rows(data_dir, countries, EUROPE_NODE))
        # each modelled country outside the EU region is a supply region of its own
        # (self-sufficiency chart); only primary energy has statistics there
        for c in countries:
            if c not in region:
                parts.append(primary_rows(data_dir, [c], c))
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------------------
# phasing out imported gas and oil (pypsa2html "supply" page, table supply.phaseout)
# ---------------------------------------------------------------------------
PHASEOUT_TABLE = "supply.phaseout"
#: Eurostat partner -> supplier group of the chart (user, 2026-12-14); any other
#: partner outside the region is "Other countries". Transit countries reported as
#: partner are booked to the origin of the gas (:data:`PHASEOUT_TRANSIT`).
PHASEOUT_GROUPS = {
    "Russia": ["RU", "BY"],
    "United States": ["US"],
    "Middle East": ["QA", "SA", "IQ", "AE", "KW", "OM", "BH", "IR", "IL", "JO", "LB",
                    "SY", "YE", "ASI_NME_OTH"],
    "North Africa": ["DZ", "LY", "EG", "TN", "MA"],
    "Caspian": ["AZ", "KZ", "TM", "GE"],
    "Norway": ["NO"],
    "United Kingdom": ["UK"],
}
#: gas only: transit country -> group of the gas' origin (TN: TransMed pipeline,
#: Algerian gas; TR, RS: TurkStream, Russian gas into BG / HU; AL: TAP, Azerbaijani gas)
PHASEOUT_TRANSIT = {"TR": "Russia", "RS": "Russia", "AL": "Caspian", "TR_TANAP": "Caspian"}
#: gas only: (reporter, partner) -> partner code, where the same transit country carries
#: gas of another origin: Greece's imports "from Turkey" enter at Kipoi from TANAP
#: (Azerbaijani gas, then TAP through Albania to Italy); TurkStream reaches the EU in
#: Bulgaria (Eurostat 2025 by reporter, checked 2026-12-14)
PHASEOUT_REPORTER_TRANSIT = {("EL", "TR"): "TR_TANAP"}
PHASEOUT_OTHER = "Other countries"
#: groups shown for gas only (oil: in "Other countries")
PHASEOUT_GAS_ONLY = ("Caspian",)
#: partner codes that are aggregates, never a supplier
PHASEOUT_AGGREGATES = {"TOTAL", "EU27_2020", "EU28", "EA20", "EA19", "EXT_EU27_2020",
                       "EXT_EA20"}
#: forecast groups -> code of the production projections (fossil_production_projections.csv)
PHASEOUT_FORECAST = {"Norway": "NO", "United Kingdom": "GB"}
SRC_PHASEOUT = {
    "gas": "phase-out chart, gas 2025: Eurostat monthly nrg_ti_gasm / nrg_te_gasm (net "
           "imports per partner, TJ GCV x 0.9) and nrg_cb_gasm (indigenous production)",
    "oil": "phase-out chart, oil: domestic = Eurostat nrg_bal_c 2024 primary production "
           "(crude + NGL, O4000XBIO); net imports 2025: Eurostat monthly nrg_ti_oilm / "
           "nrg_te_oilm (EU27 aggregate, the only geo stored; CY and MT under 1 % of it; "
           "all oil O4000, thousand tonnes) in TWh at the 2024 average energy content of "
           "the region's oil imports (nrg_bal_c IMP O4000XBIO GWh / nrg_ti_oil tonnes); "
           "security view: Norway / UK surplus x share of their exports to the region "
           "(2024, as the supply table's market rule), the rest split as the world groups",
    "forecast": "Norway and UK forecasts: data/fossil_production_projections.csv "
                "(Norwegian Offshore Directorate 2026, NSTA October 2026), relative to 2025",
}


def _phaseout_groups(net: pd.Series, fuel: str) -> dict[str, float]:
    """Net imports per partner -> **net per supplier group** (user, 2026-12-14: the
    region's net exports to a partner, e.g. Ukraine or Switzerland, are deducted from
    its group, so that the groups add up to the net imports); a group with net exports
    in total is set to 0 (logged)."""
    where = {p: g for g, ps in PHASEOUT_GROUPS.items() for p in ps}
    if fuel == "gas":
        where.update(PHASEOUT_TRANSIT)
    else:  # oil: the Caspian with the other countries (user, 2026-12-14)
        where = {p: (PHASEOUT_OTHER if g in PHASEOUT_GAS_ONLY else g) for p, g in where.items()}
    out = {g: 0.0 for g in [*PHASEOUT_GROUPS, PHASEOUT_OTHER]
           if fuel == "gas" or g not in PHASEOUT_GAS_ONLY}
    for partner, value in net.items():
        out[where.get(partner, PHASEOUT_OTHER)] += float(value)
    for group, value in out.items():
        if value < 0:
            logger.warning("phase-out %s: %s is a net export (%.1f TWh): set to 0", fuel,
                           group, value)
            out[group] = 0.0
    return out


def _forecast_rows(data_dir: Path, fuel: str) -> dict[str, float]:
    """``trajectory <group>|<year>`` = production(year) / production(YEAR), every year of
    the projections file after YEAR (linear in between, as the model)."""
    proj = pd.read_csv(data_dir.parent / "fossil_production_projections.csv", comment="#")
    out = {}
    for group, code in PHASEOUT_FORECAST.items():
        p = proj.loc[(proj.country == code) & (proj.fuel == fuel)].set_index("year").value
        if p.empty:
            continue
        p = p.groupby(level=0).mean().sort_index()
        base = float(np.interp(YEAR, p.index, p.values))
        for year in [y for y in p.index if y > YEAR]:
            out[f"trajectory {group}|{year}"] = float(p[year]) / base
    return out


def _security_rows(data_dir: Path, bal_all: pd.DataFrame, geos: list[str],
                   net: pd.Series, node: str) -> dict[str, float]:
    """Oil from the security point of view (user, 2026-12-14), the market rule of the
    supply.region rows (:func:`_market_rule`): Norway and the UK supply only their
    surplus (net exports, 2024 balance) x the share of their exports going to the
    region; the rest of the net imports comes from the world groups, split as their
    2025 net imports. Rows ``oil security|<group>`` (2025) and ``oil security|<group>|
    <year>`` for Norway and the UK: share x max(0, production(year) - own use 2024),
    production on the official forecast (fossil_production_projections.csv), own use =
    production - surplus of 2024."""
    proj = pd.read_csv(data_dir.parent / "fossil_production_projections.csv", comment="#")
    rows, inflow = {}, 0.0
    for group, code in PHASEOUT_FORECAST.items():
        geo = EUROSTAT_GEO.get(code, code)
        prod, imp, exp = _balance_of(data_dir, bal_all, geo, "oil", 2024)
        surplus = max(0.0, exp - imp)
        share = export_share_to(data_dir, geos, geo, "oil", ["2024"]) if surplus else 0.0
        own = prod - surplus
        rows[f"oil security|{group}"] = share * surplus
        inflow += share * surplus
        p = proj.loc[(proj.country == code) & (proj.fuel == "oil")].set_index("year").value
        p = p.groupby(level=0).mean().sort_index()
        base = float(np.interp(2024, p.index, p.values))
        for year in [y for y in p.index if y > YEAR]:
            rows[f"oil security|{group}|{year}"] = share * max(0.0, prod * p[year] / base - own)
        logger.info("%s security oil %s: production %.0f, surplus %.0f, share %.3f -> %.0f "
                    "TWh (2024)", node, group, prod, surplus, share, share * surplus)
    world = _phaseout_groups(net, "oil")
    for group in PHASEOUT_FORECAST:
        world.pop(group, None)
    total = sum(world.values())
    rest = max(0.0, float(net.sum()) - inflow)
    for group, value in world.items():
        rows[f"oil security|{group}"] = rest * value / total if total > 0 else 0.0
    return rows


def phaseout_rows(data_dir: Path, region: list[str], node: str = "EU") -> pd.DataFrame:
    """Rows of :data:`PHASEOUT_TABLE` [TWh/year] for one region (model country codes):
    ``<fuel>|<group>`` net imports of YEAR per supplier group and ``<fuel>|Domestic
    production``, ``<fuel>|demand`` (production + imports - exports, every partner
    outside the region), and the Norway / UK forecasts ``<fuel>|trajectory <group>|<year>``
    (ratios). Fuels: gas, and oil when the monthly oil trade files are there."""
    trade = data_dir / "eurostat_trade"
    geos = [EUROSTAT_GEO.get(c, c) for c in region]
    inside = set(geos)
    months = [f"{YEAR}-{m:02d}" for m in range(1, 13)]
    rows: dict[str, float] = {}
    sources = []

    def net_by_partner(table: str, siecs: list[str], unit: str, factor: float,
                       reporters: list[str] = geos) -> pd.Series:
        flows = {}
        for direction in ("ti", "te"):
            t = read_eurostat(trade / f"nrg_{direction}_{table}.tsv", months)
            t = t.loc[t.siec.isin(siecs) & (t.unit == unit) & t.geo.isin(reporters)]
            short = sorted(t.loc[(t.partner == "TOTAL") & (t.n < 12)].geo.unique())
            t = t.loc[~t.partner.isin(inside | PHASEOUT_AGGREGATES)]
            if table == "gasm":
                t = t.assign(partner=[PHASEOUT_REPORTER_TRANSIT.get((g, p_), p_)
                                      for g, p_ in zip(t.geo, t.partner)])
            if short:
                logger.warning("phase-out %s %s %d: months missing for %s", table,
                               direction, YEAR, short)
            flows[direction] = t.groupby("partner").value.sum() * factor
        return flows["ti"].sub(flows["te"], fill_value=0.0)

    def book(fuel, net, domestic):
        for group, value in _phaseout_groups(net, fuel).items():
            rows[f"{fuel}|{group}"] = value
        rows[f"{fuel}|Domestic production"] = domestic
        rows[f"{fuel}|demand"] = domestic + float(net.sum())
        for key, value in _forecast_rows(data_dir, fuel).items():
            rows[f"{fuel}|{key}"] = value
        logger.info("%s phase-out %s %d: domestic %.0f, net imports %.0f TWh (%s)", node,
                    fuel, YEAR, domestic, net.sum(), ", ".join(
                        f"{g} {v:.0f}" for g, v in _phaseout_groups(net, fuel).items()))

    # gas: TJ GCV -> TWh NCV
    twh = GAS_NCV_PER_GCV / 3600
    cb = read_eurostat(trade / "nrg_cb_gasm.tsv", months)
    cb = cb.loc[(cb.unit == "TJ_GCV") & (cb.siec == "G3000") & cb.geo.isin(geos)
                & (cb.nrg_bal == "IPRD")]
    book("gas", net_by_partner("gasm", ["G3000"], "TJ_GCV", twh), cb.value.sum() * twh)
    sources.append(SRC_PHASEOUT["gas"])

    # oil: thousand tonnes -> TWh at the 2024 energy content of the region's imports
    # the monthly oil trade is stored for the EU27 aggregate only (the full dataset is
    # too big for the API): oil only when the region is the EU27
    # (a region of the EU27 without its smallest members, e.g. the PatEx countries
    # without CY and MT, takes the EU27's: under 1 % of its oil imports)
    eu27 = inside <= EU27_GEOS and EU27_GEOS - inside <= {"CY", "MT"}
    if not eu27:
        logger.warning("phase-out: region is not the EU27, no monthly oil trade: gas only")
    elif (trade / "nrg_ti_oilm.tsv").exists() and (trade / "nrg_te_oilm.tsv").exists():
        if inside != EU27_GEOS:
            logger.info("phase-out oil: EU27 trade used for the region (missing %s)",
                        sorted(EU27_GEOS - inside))
        bal = read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", ["2024"])
        bal = bal.loc[(bal.unit == "GWH") & bal.geo.isin(geos) & (bal.nrg_bal == "IMP")
                      & (bal.siec == "O4000XBIO")]
        ti = read_eurostat(trade / "nrg_ti_oil.tsv", ["2024"])
        ti = ti.loc[(ti.unit == "THS_T") & ti.geo.isin(geos) & (ti.siec == "O4000XBIO")
                    & (ti.partner == "TOTAL")]
        per_kt = bal.value.sum() / 1e3 / ti.value.sum()  # TWh per thousand tonnes
        logger.info("%s phase-out oil: %.4f TWh per kt (%.1f GJ/t)", node, per_kt,
                    per_kt * 3600)
        # domestic: Eurostat 2024 primary production of crude oil + NGL (O4000XBIO), as
        # the supply.region rows and the basis of the model's caps (no 2025 balance yet;
        # the monthly nrg_cb_oilm has crude only)
        allbal = read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", ["2024"])
        allbal = allbal.loc[allbal.unit == "GWH"]
        prod = allbal.loc[allbal.geo.isin(geos) & (allbal.nrg_bal == "PPRD")
                          & (allbal.siec == "O4000XBIO")].value.sum() / 1e3
        net = net_by_partner("oilm", OIL_MONTHLY_SIECS, "THS_T", per_kt, ["EU27_2020"])
        book("oil", net, prod)
        rows.update(_security_rows(data_dir, allbal, geos, net, node))
        sources.append(SRC_PHASEOUT["oil"])
    else:
        logger.warning("phase-out: no monthly oil trade (nrg_ti_oilm / nrg_te_oilm): gas only")
    sources.append(SRC_PHASEOUT["forecast"])
    return pd.DataFrame([
        {"node": node, "table": PHASEOUT_TABLE, "row": k, "value": v,
         "unit": "ratio" if "|trajectory " in k else "TWh/year",
         "source": " | ".join(sources)}
        for k, v in rows.items()
    ])


#: monthly oil trade product: all oil (crude, NGL, feedstocks and petroleum products)
OIL_MONTHLY_SIECS = ["O4000"]
#: Eurostat geo codes of the EU27
EU27_GEOS = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "EL", "ES", "FI", "FR", "HR",
             "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI",
             "SK"}


def phaseout_table(groups, loc_country, countries, data_dir: Path) -> pd.DataFrame:
    """:func:`phaseout_rows` of the EU supply region (as :func:`supply_table`)."""
    eu = sorted({loc_country[m] for m in groups.get("EU", []) if m in loc_country})
    return phaseout_rows(data_dir, eu or countries, "EU" if eu else "ALL")


def aggregate(country_rows: pd.DataFrame, groups: dict[str, list[str]],
              loc_country: dict[str, str], countries: list[str]) -> pd.DataFrame:
    """Sum country rows into every multi-country group whose members all have the table."""
    out = []
    for code, members in groups.items():
        member_cts = sorted({loc_country[m] for m in members if m in loc_country})
        if code in member_cts and len(member_cts) == 1:
            continue  # a country group: rows already per country
        for table, t in country_rows.groupby("table"):
            have = set(t.node)
            missing = [c for c in member_cts if c not in have]
            if missing:
                logger.warning("%s: %s left out (no statistics for %s)", code, table, missing)
                continue
            part = t.loc[t.node.isin(member_cts)]
            summed = part.groupby(["row", "unit"], as_index=False).value.sum()
            summed["source"] = " | ".join(dict.fromkeys(
                s for src in part.source for s in src.split(" | ")))
            summed["node"], summed["table"] = code, table
            out.append(summed)
    return pd.concat(out) if out else pd.DataFrame()


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    p.add_argument("report_config", type=Path)
    p.add_argument("existing_config", type=Path)
    p.add_argument("powerplants", type=Path)
    p.add_argument("data_dir", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--check", type=Path, help="Ember capacity check CSV")
    p.add_argument("--gap", type=float, default=5.0, help="flag gaps above this (%%)")
    p.add_argument("--batteries", type=Path,
                   help="existing_batteries_2025.csv (default: <data_dir>/../"
                   "existing_batteries/existing_batteries_2025.csv)")
    p.add_argument("--batteries-only", action="store_true",
                   help="replace only the battery rows of an existing <out>")
    p.add_argument("--res-share-only", action="store_true",
                   help="replace only the renewable-share rows of an existing <out>")
    p.add_argument("--trend-only", action="store_true",
                   help="replace only the deployment-pace rows (trend.capacity) of an "
                   "existing <out>")
    p.add_argument("--phaseout-only", action="store_true",
                   help="replace only the phase-out rows (supply.phaseout) of an existing <out>")
    p.add_argument("--supply-only", action="store_true",
                   help="replace only the supply-region rows (supply.region) of an "
                   "existing <out>")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("pypsa2html").setLevel(logging.WARNING)
    logging.getLogger("pypsa").setLevel(logging.WARNING)

    report_cfg = yaml.safe_load(a.report_config.read_text())
    real, groups = node_groups(report_cfg)
    loc_country = country_of(groups)
    countries = sorted(set(loc_country.values()))
    logger.info("report: %d locations, countries %s", len(real), countries)
    global BATTERIES_CSV
    BATTERIES_CSV = a.batteries or (
        a.data_dir.parent / "existing_batteries" / "existing_batteries_2025.csv")
    if a.batteries_only:
        old = pd.read_csv(a.out)
        kept = old.loc[~old.row.isin(BATTERY_ROWS)]
        new = battery_rows(countries, groups).assign(year=YEAR)[old.columns]
        pd.concat([kept, new]).to_csv(a.out, index=False)
        logger.info("%s: %d battery rows replaced by %d", a.out, len(old) - len(kept),
                    len(new))
        return

    if a.res_share_only:
        old = pd.read_csv(a.out)
        kept = old.loc[old.table != "indicator.res_share"]
        new = res_share_rows(a.data_dir.parent / "res_share" / "nrg_ind_ren.tsv",
                             countries, groups).assign(year=YEAR)[old.columns]
        pd.concat([kept, new]).to_csv(a.out, index=False)
        logger.info("%s: %d renewable-share rows replaced by %d", a.out,
                    len(old) - len(kept), len(new))
        return

    if a.supply_only:
        old = pd.read_csv(a.out)
        kept = old.loc[old.table != SUPPLY_TABLE]
        new = supply_table(groups, loc_country, countries, a.data_dir)
        new = new.assign(year=YEAR)[old.columns]
        pd.concat([kept, new]).to_csv(a.out, index=False)
        logger.info("%s: %d supply rows replaced by %d", a.out, len(old) - len(kept), len(new))
        return

    if a.phaseout_only:
        old = pd.read_csv(a.out)
        kept = old.loc[old.table != PHASEOUT_TABLE]
        new = phaseout_table(groups, loc_country, countries, a.data_dir)
        new = new.assign(year=YEAR)[old.columns]
        pd.concat([kept, new]).to_csv(a.out, index=False)
        logger.info("%s: %d phase-out rows replaced by %d", a.out, len(old) - len(kept),
                    len(new))
        return

    if a.trend_only:
        old = pd.read_csv(a.out)
        kept = old.loc[old.table != "trend.capacity"]
        rows = trend_rows(read_ember(a.data_dir / "ember_global" / "yearly_full_release_europe.csv"),
                          countries)
        new = pd.concat([rows, aggregate(rows, groups, loc_country, countries)])
        new = new.assign(year=YEAR)[old.columns]
        pd.concat([kept, new]).to_csv(a.out, index=False)
        logger.info("%s: %d trend rows replaced by %d", a.out, len(old) - len(kept), len(new))
        return

    gas = gas_fleet(a.powerplants)
    caps, ctx = network_capacities(a.existing_config, real, gas)
    # capacities: real locations, then countries and groups as sums of locations
    loc_rows = caps.copy()
    by_group = []
    for code, members in groups.items():
        part = loc_rows.loc[loc_rows.node.isin(members)]
        if part.empty:
            continue
        summed = part.groupby(["table", "row", "unit", "source"], as_index=False).value.sum()
        summed["node"] = code
        by_group.append(summed)
    caps = pd.concat([loc_rows, *by_group])

    data = a.data_dir
    ember = read_ember(data / "ember_global" / "yearly_full_release_europe.csv")
    country_rows = pd.concat([
        battery_rows(countries, groups),
        trend_rows(ember, countries),
        res_share_rows(data.parent / "res_share" / "nrg_ind_ren.tsv", countries, groups),
        generation_rows(read_ember(data / "ember" / "release_generation_yearly_europe.csv"),
                        countries),
        pd.concat([
            fec_eurostat(data / "eurostat" / "nrg_bal_c_fc.tsv", countries),
            fec_dukes(data / "dukes" / "DUKES_1.1.xlsx") if "GB" in countries else None,
            fec_bfe(data / "bfe" / "7519-GEST_2025_Tabellen.xlsx") if "CH" in countries else None,
        ]).assign(table="indicator.fec_matrix", unit="TWh/year"),
        co2_rows(data / "inventory" / "env_air_gge_co2.csv",
                 data / "inventory" / "uk_co2_2024_crf_mapped.csv",
                 countries).assign(table="indicator.ghg_sector", unit="MtCO2/year"),
    ])
    # batteries: never summed into groups (most countries unknown); EU total given
    summable = country_rows.loc[(country_rows.row != "Grid-scale battery")
                                & (country_rows.table != "indicator.res_share")
                                & (country_rows.row != "battery power")]
    out = pd.concat([caps, country_rows, aggregate(summable, groups, loc_country, countries),
                     supply_table(groups, loc_country, countries, data),
                     phaseout_table(groups, loc_country, countries, data)])
    out["year"] = YEAR
    out = out[["node", "table", "row", "year", "value", "unit", "source"]]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.out, index=False)
    logger.info("%s: %d rows, tables %s", a.out, len(out), sorted(out.table.unique()))

    for code in [c for c in groups if c in ("EU", "ALL")]:
        fec = out.loc[(out.node == code) & (out.table == "indicator.fec_matrix")].value.sum()
        co2 = out.loc[(out.node == code) & (out.table == "indicator.ghg_sector")].value.sum()
        gen = out.loc[(out.node == code) & (out.table == "balance.electricity")
                      & out.row.str.startswith("supply:") & (out.row != "supply:AC")].value.sum()
        logger.info("%s: final energy %.0f TWh, CO2 %.0f Mt, generation %.0f TWh",
                    code, fec, co2, gen / 1e6)

    if a.check:
        check = capacity_check(ctx, ember, gas, countries, a.gap)
        check.round(3).to_csv(a.check)
        totals = check.groupby("group")[["model_GW", "ember_2025_GW"]].sum()
        totals["gap_pct"] = (totals.model_GW / totals.ember_2025_GW - 1) * 100
        flag = check.columns[-1]
        totals["countries_flagged"] = check.loc[check[flag]].groupby("group").size()
        print(totals.round(1).fillna(0).to_string())


if __name__ == "__main__":
    main()
