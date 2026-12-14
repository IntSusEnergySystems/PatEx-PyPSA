"""PatEx CO2 factors of fossil fuels → PyPSA-Eur ``CO2 intensity`` per carrier.

PyPSA-Eur computes combustion CO2 itself, from the fuel it supplies and one CO2
intensity per carrier (``costs.at[carrier, "CO2 intensity"]``, tCO2/MWh). PatEx has
one factor per sector and fuel (diesel, gasoline, kerosene, ...), read from its
dataset (they are inputs, not in the run pickle). For each PyPSA-Eur carrier the
PatEx factors are averaged, weighted by the fossil final energy PatEx uses in the
countries and horizon of the bundle.

Only ``load_co2_factors`` needs the ``patex`` package (PatEx environment and access to
the dataset); the rest needs pandas only.
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)

#: (sector, PatEx dataset module, variable, unit factor to tCO2/MWh)
FACTOR_SOURCES = [
    ("ind", "ind", "ind-combustion-emission-factor", 1.0),  # Mt/TWh
    ("tra", "tra", "tra-combustion-emission-factor", 1.0),  # Mt/TWh
    ("agr", "agr", "agr-combustion-emission-factor", 1.0),  # Mt/TWh
    ("bld", "bld", "bld-emission-factor", 1e-3),  # g/kWh
    # power and heat plants, by primary-energy-carrier (waste-to-energy, audit #2)
    ("elc", "elc", "elc-emission-factor", 1e-3),  # g/kWh
]

#: PyPSA-Eur carrier → PatEx fossil carriers it stands for
PYPSA_CARRIERS = {
    "gas": ["gaseous-ff-natural"],
    "oil": [
        "liquid-ff-oil",
        "liquid-ff-diesel",
        "liquid-ff-gasoline",
        "liquid-ff-kerosene",
        "liquid-ff-marinefueloil",
    ],
    "coal": ["solid-ff-coal"],
}

#: sector → PatEx run variables holding its final energy by ``energy-carrier``
ENERGY_VARIABLES = {
    "ind": ["ind_energy-demand-by-carrier-feedstock[TWh]"],
    "tra": [
        "tra_energy-demand-domestic-by-carrier-user-vehicule[TWh]",
        "tra_energy-demand-bunkers-by-type-carrier[TWh]",
    ],
    "agr": ["agr_energy-demand-by-vector[TWh]"],
    "bld": ["bld_energy-demand[TWh]"],
}

FACTOR = "tCO2/MWh"


def load_co2_factors(dataset: str, countries: list[str]) -> pd.DataFrame:
    """CO2 factors ``Country, sector, energy-carrier, tCO2/MWh`` from a PatEx dataset.

    ``countries`` are PatEx codes (``EL`` for Greece). Factors that depend on another
    dimension (building type) are averaged over it.
    """
    from patex.core.data import RCP
    from patex.core.dataset import Dataset

    ds = Dataset(dataset, country_filter="|".join(countries), max_year=2050, levers={})
    parts = []
    for sector, module, name, unit in FACTOR_SOURCES:
        df = ds.load(module, name, RCP)
        value = next(c for c in df.columns if c.startswith(name + "["))
        co2 = df[df["gaes"] == "CO2"].rename(
            columns={"primary-energy-carrier": "energy-carrier"}
        )
        f = co2.groupby(["Country", "energy-carrier"])[value].mean().mul(unit)
        parts.append(f.rename(FACTOR).reset_index().assign(sector=sector))
    return pd.concat(parts, ignore_index=True)[["Country", "sector", "energy-carrier", FACTOR]]


def fossil_energy(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """PatEx final energy ``Country, Years, sector, energy-carrier, TWh`` of fossil fuels."""
    fossil = {c for cs in PYPSA_CARRIERS.values() for c in cs}
    parts = []
    for sector, variables in ENERGY_VARIABLES.items():
        for variable in variables:
            t = tables[variable]
            t = t[t["energy-carrier"].isin(fossil)]
            e = t.groupby(["Country", "Years", "energy-carrier"])[variable].sum()
            parts.append(e.rename("TWh").reset_index().assign(sector=sector))
    out = pd.concat(parts, ignore_index=True)
    return out.groupby(["Country", "Years", "sector", "energy-carrier"], as_index=False)["TWh"].sum()


def co2_intensity(energy: pd.DataFrame, factors: pd.DataFrame, horizon: int) -> pd.Series:
    """PyPSA-Eur carrier → CO2 intensity [tCO2/MWh], PatEx factors weighted by energy.

    A (sector, fuel) used in the run without a factor fails, so that no fossil
    energy is silently counted as CO2-free.
    """
    e = energy[energy["Years"] == horizon]
    merged = e.merge(factors, on=["Country", "sector", "energy-carrier"], how="left")
    missing = merged[merged[FACTOR].isna() & (merged["TWh"] > 0)]
    if not missing.empty:
        raise ValueError(f"no PatEx CO2 factor for:\n{missing.drop_duplicates(['sector', 'energy-carrier'])}")
    out = {}
    for carrier, fuels in PYPSA_CARRIERS.items():
        sel = merged[merged["energy-carrier"].isin(fuels)]
        total = sel["TWh"].sum()
        if total > 0:
            out[carrier] = (sel["TWh"] * sel[FACTOR]).sum() / total
        else:  # no use of this fuel left: plain mean of the factors
            final = factors["sector"].isin(ENERGY_VARIABLES)  # final-energy sectors only
            out[carrier] = factors.loc[final & factors["energy-carrier"].isin(fuels), FACTOR].mean()
    return pd.Series(out, name="CO2 intensity").rename_axis("carrier")


def co2_weights(
    energy: pd.DataFrame,
    factors: pd.DataFrame,
    tables: dict[str, pd.DataFrame],
    horizon: int,
) -> pd.DataFrame:
    """Per country: fossil final energy ``<carrier> TWh`` and its CO2 ``<carrier> MtCO2``
    per PyPSA-Eur carrier, refinery ``oil refining MtCO2`` (before capture) and
    ``oil refining TWh`` (output), so that a run can weight the intensities over the
    countries it models (audit #21; ``weighted_co2_intensity``)."""
    e = energy[energy["Years"] == horizon]
    merged = e.merge(factors, on=["Country", "sector", "energy-carrier"], how="left")
    merged["MtCO2"] = merged["TWh"] * merged[FACTOR].fillna(0.0)
    cols = {}
    for carrier, fuels in PYPSA_CARRIERS.items():
        sel = merged[merged["energy-carrier"].isin(fuels)]
        cols[f"{carrier} TWh"] = sel.groupby("Country")["TWh"].sum()
        cols[f"{carrier} MtCO2"] = sel.groupby("Country")["MtCO2"].sum()
    em = tables[REFINERY_EMISSIONS]
    em = em[
        (em["Years"] == horizon)
        & (em["emissions-or-capture"] == "emissions")
        & (em["module"] == "elc")
        & (em["sector"] == "refineries")
    ]
    out = tables[REFINERY_OUTPUT]
    out = out[
        (out["Years"] == horizon)
        & (out["way-of-production"] == "refineries-oil")
        & (out["energy-carrier"] == "liquid")
    ]
    cols["oil refining MtCO2"] = em.groupby("Country")[REFINERY_EMISSIONS].sum()
    cols["oil refining TWh"] = out.groupby("Country")[REFINERY_OUTPUT].sum()
    return pd.DataFrame(cols).fillna(0.0).rename_axis("country")


def weighted_co2_intensity(
    weights: pd.DataFrame, countries: list[str], fallback: pd.Series
) -> pd.Series:
    """CO2 intensities [tCO2/MWh] over ``countries`` (the PatEx countries of a run):
    Σ MtCO2 / Σ TWh per carrier and for ``oil refining`` (per MWh of output). A carrier
    the countries do not use keeps its ``fallback`` value (the bundle's, all countries)."""
    w = weights.reindex([c for c in countries if c in weights.index])
    out = fallback.copy()
    for carrier in [*PYPSA_CARRIERS, "oil refining"]:
        twh = w.get(f"{carrier} TWh", pd.Series(dtype=float)).sum()
        if twh > 0:
            out[carrier] = w[f"{carrier} MtCO2"].sum() / twh
    return out


def industry_factor(factors: pd.DataFrame, carrier: str) -> pd.Series:
    """Country → PatEx industry CO2 factor of ``carrier`` [tCO2/MWh = MtCO2/TWh]."""
    f = factors[(factors["sector"] == "ind") & (factors["energy-carrier"] == carrier)]
    return f.set_index("Country")[FACTOR]


#: PatEx sankey (transformation input of solid waste to electricity / heat) and the
#: production by primary carrier that splits it into non-renewable and renewable waste
SANKEY = "elc_energy-sankey-detailed[TWh]"
NET_BY_FUEL = "elc_net-energy-production-by-carrier-primary-carrier-way-of-prod[TWh]"
GROSS_BY_FUEL = "elc_gross-energy-production-by-carrier-way-of-prod[TWh]"
WASTE_NONRES, WASTE_RES = "solid-waste-nonres", "solid-waste-res"


def waste_to_energy(
    tables: dict[str, pd.DataFrame], factors: pd.DataFrame, horizon: int
) -> pd.DataFrame:
    """Waste burned in PatEx's power and heat plants, per country: non-renewable
    ``fuel`` [TWh] and ``co2`` [MtCO2] (audit #2, ``patex.waste_to_energy``), and the
    renewable (biogenic) part ``fuel_res`` [TWh] (audit #7, ``patex.renewable_waste``).

    PatEx books the solid waste input of power and heat plants in its sankey
    (``transformation-input`` → electricity / heat) without the renewable split. The
    plants burn one mix, so the non-renewable share of the fuel is its share of the
    production from waste: net electricity (CHP and waste plants) for the electricity
    input, gross heat for the heat input (one carrier without waste production: the
    other's split). CO2 = fuel × PatEx's power-sector factor of
    non-renewable waste (physical, before PatEx's inventory calibration, as for every
    other fuel, T27). Renewable waste emits nothing (factor 0 in PatEx).
    """
    sk = tables[SANKEY]
    sk = sk[
        (sk["Years"] == horizon)
        & (sk["source"] == "transformation-input")
        & (sk["label"] == "solid-waste")
        & sk["target"].isin(["electricity", "heat"])
    ]
    fuel_in = sk.groupby(["Country", "target"])[SANKEY].sum().unstack(fill_value=0.0)
    fuel_in = fuel_in.reindex(columns=["electricity", "heat"], fill_value=0.0)

    def nonres_share(variable: str, carrier: str) -> pd.Series:
        t = tables[variable]
        t = t[
            (t["Years"] == horizon)
            & (t["energy-carrier"] == carrier)
            & t["primary-energy-carrier"].isin([WASTE_NONRES, WASTE_RES])
        ]
        p = t.groupby(["Country", "primary-energy-carrier"])[variable].sum().unstack(fill_value=0.0)
        p = p.reindex(columns=[WASTE_NONRES, WASTE_RES], fill_value=0.0)
        return p[WASTE_NONRES] / p.sum(axis=1).where(lambda x: x > 0)

    shares = pd.DataFrame(
        {
            "electricity": nonres_share(NET_BY_FUEL, "electricity"),
            "heat": nonres_share(GROSS_BY_FUEL, "heat"),
        }
    ).reindex(fuel_in.index)
    # a carrier without waste production (ES heat): the other carrier's split
    shares = shares.fillna({"electricity": shares["heat"], "heat": shares["electricity"]})
    orphan = (fuel_in > 1e-6) & shares.isna()
    if orphan.any().any():
        raise ValueError(f"PatEx waste fuel without waste production:\n{fuel_in[orphan.any(axis=1)]}")
    fuel = (fuel_in * shares.fillna(0.0)).sum(axis=1)
    fuel_res = (fuel_in * (1.0 - shares.fillna(1.0))).sum(axis=1)
    f = factors[(factors["sector"] == "elc") & (factors["energy-carrier"] == WASTE_NONRES)]
    f = f.set_index("Country")[FACTOR].reindex(fuel.index)
    if f[fuel > 0].isna().any():
        raise ValueError(f"no PatEx power CO2 factor of {WASTE_NONRES} for {list(f.index[f.isna() & (fuel > 0)])}")
    return pd.DataFrame({"fuel": fuel, "co2": fuel * f.fillna(0.0), "fuel_res": fuel_res})


REFINERY_EMISSIONS = "clm_emissions-by-em-or-capt-module-sector[MtCO2e]"
REFINERY_OUTPUT = "elc_net-energy-production-by-carrier-way-of-prod[TWh]"


def refinery_co2_intensity(tables: dict[str, pd.DataFrame], horizon: int) -> float:
    """PatEx refinery CO2 per MWh of oil products [tCO2/MWh], over every country of the run.

    Emissions before capture over refinery output, like PyPSA-Eur's
    ``oil_refining_emissions`` (CO2 per MWh of fossil oil delivered by refining).
    """
    em = tables[REFINERY_EMISSIONS]
    em = em[
        (em["Years"] == horizon)
        & (em["emissions-or-capture"] == "emissions")
        & (em["module"] == "elc")
        & (em["sector"] == "refineries")
    ][REFINERY_EMISSIONS].sum()
    out = tables[REFINERY_OUTPUT]
    out = out[
        (out["Years"] == horizon)
        & (out["way-of-production"] == "refineries-oil")
        & (out["energy-carrier"] == "liquid")
    ][REFINERY_OUTPUT].sum()
    if out <= 0:
        if abs(em) <= 1e-9:
            # no refinery left (e.g. a PAC country run in 2050): nothing to emit
            logger.warning("no PatEx refinery output nor emissions in %d: intensity 0", horizon)
            return 0.0
        raise ValueError(f"PatEx refinery emissions without refinery output in {horizon}")
    return em / out


#: Emissions of the 1990 inventory scope with no flow in PyPSA-Eur (audit #10): bundle
#: column → (PatEx run variable, dimension, values). PatEx's energy-sector ``others``
#: are CO2e (CO2 + CH4 + N2O, ``energy_supply.carbon.other_emissions``); agriculture
#: liming and urea are CO2.
OTHERS = "elc_emissions-by-way-of-prod[MtCO2e]"
AGRICULTURE = "agr_emissions-by-emissions-type-gaes[MtCO2e]"
NON_MODELLED = {
    "non-modelled co2 solid fuels": "solid-fuel-manufacturing",  # CRF 1.A.1.c
    "non-modelled co2 fugitive": "fugitive",  # CRF 1.B
}
NON_MODELLED_AGRICULTURE = {
    "non-modelled co2 agriculture": ["3G-liming", "3H-urea-application"],  # CRF 3.G, 3.H
}
NON_MODELLED_COLUMNS = [*NON_MODELLED, *NON_MODELLED_AGRICULTURE]
INVENTORY = "co2[Mt]"


def load_other_energy_inventory(dataset: str, countries: list[str]) -> pd.DataFrame:
    """PatEx's inventory CO2 of the energy-sector ``others`` (``elc/power-gaes-additional``,
    historical years): ``Country, Years, way-of-production, co2[Mt]``."""
    from patex.core.data import OTS_ONLY
    from patex.core.dataset import Dataset

    ds = Dataset(dataset, country_filter="|".join(countries), max_year=2050, levers={})
    df = ds.load("elc", "power-gaes-additional", OTS_ONLY)
    df = df[df["gaes"] == "CO2"]
    df = df.groupby(["Country", "Years", "way-of-production"], as_index=False)[
        "power-gaes-additional[Gt]"
    ].sum()
    df[INVENTORY] = df.pop("power-gaes-additional[Gt]") * 1000.0
    return df


def non_modelled_co2(
    tables: dict[str, pd.DataFrame], inventory: pd.DataFrame, horizon: int
) -> pd.DataFrame:
    """CO2 [Mt] per country of the inventory items PyPSA-Eur has no flow for (audit #10):
    solid fuel manufacturing (coke ovens…, CRF 1.A.1.c), fugitive (1.B), agricultural
    liming and urea (3.G, 3.H).

    PatEx scales each gas of the energy-sector ``others`` on the refinery emissions
    with the last inventory year's ratio, and reports their CO2e sum. The CO2 part at
    the horizon = CO2e × the CO2 share of that last year (inventory CO2 / PatEx CO2e,
    per country and item): exact while the refineries' gas mix stays as it was.
    """
    others = tables[OTHERS]
    last = int(inventory["Years"].max())
    inv = inventory[inventory["Years"] == last].set_index(["Country", "way-of-production"])[
        INVENTORY
    ]

    def by_item(year: int) -> pd.Series:
        t = others[others["Years"] == year]
        return t.groupby(["Country", "way-of-production"])[OTHERS].sum()

    base = by_item(last)
    share = (inv.reindex(base.index) / base.where(base > 0)).fillna(1.0).clip(0.0, 1.0)
    co2 = by_item(horizon)
    co2 = (co2 * share.reindex(co2.index).fillna(1.0)).unstack(fill_value=0.0)
    out = pd.DataFrame(
        {col: co2[wop] if wop in co2 else 0.0 for col, wop in NON_MODELLED.items()},
        index=co2.index,
    )
    agr = tables[AGRICULTURE]
    for col, types in NON_MODELLED_AGRICULTURE.items():
        a = agr[(agr["Years"] == horizon) & (agr["gaes"] == "CO2") & agr["emission-type"].isin(types)]
        out = out.reindex(out.index.union(a["Country"].unique()))
        out[col] = a.groupby("Country")[AGRICULTURE].sum().reindex(out.index).fillna(0.0)
    return out.fillna(0.0)[NON_MODELLED_COLUMNS]
