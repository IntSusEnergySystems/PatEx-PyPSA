"""
Crude-by-origin oil export shares of GB and NO to the EU (fork
``data/fossil_export_shares_origin.csv``, ``import_limits.export_shares`` with
``export_share_basis: cap``).

    share = EU27 imports of crude oil and NGL produced in the country
            / the country's crude oil and NGL production, summed over 2023 and 2024

Crude oil and NGL are the only oil flows that the joint IEA / Eurostat oil questionnaire
records by country of origin (refined products: by country of consignment, which
includes refining and re-export hubs such as GB and CH): the one standard basis for
"oil produced in a modelled country that reaches the EU". The same definition is used
in the statistics column (``build_statistics_2025._market_rule``) and in the model
report (pypsa2html ``SupplyBalance.origin_extra``).

* EU27 imports: Eurostat ``nrg_bal_c`` imports (GWh NCV) of crude oil (``O4100_TOT``)
  and NGL (``O4200``) of each EU27 country, split by partner with the shares of
  ``nrg_ti_oil`` (thousand tonnes, same siec);
* production: NO Eurostat ``nrg_bal_c`` ``PPRD`` of the same siecs; GB DESNZ DUKES 2026
  table 1.1, primary oils (crude oil, NGL, feedstocks), ktoe GCV x 0.95 (Eurostat stops
  GB in 2020).

    python scripts/build_export_shares_origin.py <data/statistics_2025> <out.csv>

Run in the PyPSA-Eur pixi env.
"""

import argparse
import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import build_statistics_2025 as stats  # noqa: E402

EU27 = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "EL", "HR",
        "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
YEARS = ("2023", "2024")
#: model country -> Eurostat partner code
PARTNERS = {"GB": "UK", "NO": "NO"}
#: crude oil and NGL: recorded by country of origin
SIECS = ["O4100_TOT", "O4200"]


def eu_imports_by_origin(data_dir: Path, partner: str, year: str) -> float:
    """EU27 imports of crude oil and NGL produced in ``partner`` [TWh NCV] in ``year``."""
    trade = data_dir / "eurostat_trade"
    bal = stats.read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", [year])
    bal = bal.loc[(bal.unit == "GWH") & bal.geo.isin(EU27) & (bal.nrg_bal == "IMP")]
    pt = stats.read_eurostat(trade / "nrg_ti_oil.tsv", [year])
    pt = pt.loc[pt.unit == "THS_T"]
    total = 0.0
    for siec in SIECS:  # partner shares per product: crude and NGL differ in energy
        with_p, tot = stats._partner_values(pt.loc[pt.siec == siec], partner)
        energy = bal.loc[bal.siec == siec].groupby("geo").value.sum() / 1e3
        total += float((energy * (with_p / tot.where(tot > 0))).dropna().sum())
    return total


def production(data_dir: Path, country: str, year: str) -> float:
    if country == "GB":
        sheet = stats._dukes_sheet(data_dir / "dukes" / "DUKES_1.1.xlsx", int(year))
        return float(sheet.loc["Production", "Primary oils"]) * 0.95 * stats.TWH_PER_KTOE
    bal = stats.read_eurostat(data_dir / "eurostat_trade" / "nrg_bal_c_pprd_imp_exp.tsv",
                              [year])
    sel = bal.loc[(bal.unit == "GWH") & (bal.geo == country) & bal.siec.isin(SIECS)
                  & (bal.nrg_bal == "PPRD")]
    return float(sel.value.sum()) / 1e3


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("data_dir", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = []
    for country, partner in PARTNERS.items():
        imp = prod = 0.0
        for year in YEARS:
            imp += eu_imports_by_origin(a.data_dir, partner, year)
            prod += production(a.data_dir, country, year)
        share = imp / prod
        logging.info(f"{country}: EU27 imports of its crude + NGL {imp:.1f}, production "
                     f"{prod:.1f} TWh ({'+'.join(YEARS)}): share {share:.4f}")
        source = ("Eurostat nrg_bal_c IMP O4100_TOT+O4200 x nrg_ti_oil partner (origin) "
                  "shares (EU27) / " + ("DUKES 2026 table 1.1 primary oils x 0.95"
                                        if country == "GB" else
                                        "Eurostat nrg_bal_c PPRD O4100_TOT+O4200"))
        rows.append({"country": country, "fuel": "oil", "share": round(share, 4),
                     "years": "-".join((YEARS[0], YEARS[-1])), "source": source})
    header = (
        "# Share of a modelled non-PatEx country's oil production that may flow into the "
        "EU (import_limits.export_shares, export_share_basis: cap).\n"
        "# EU27 imports of crude oil + NGL by country of origin / the country's crude oil + "
        "NGL production, sum of 2023 and 2024.\n"
        "# Built by PATEX_PyPSA scripts/build_export_shares_origin.py from "
        "data/statistics_2025 (README.txt there); method: docs/energy.md, \"GB / NO "
        "supply\".\n")
    a.out.write_text(header + pd.DataFrame(rows).to_csv(index=False))
    logging.info(f"{a.out} written")


if __name__ == "__main__":
    main()
