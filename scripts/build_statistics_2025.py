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
    out = pd.concat([caps, country_rows, aggregate(summable, groups, loc_country, countries)])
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
