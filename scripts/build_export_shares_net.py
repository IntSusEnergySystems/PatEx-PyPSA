"""
Net oil export shares of GB and NO to the EU (fork ``data/fossil_export_shares_net.csv``,
``import_limits.export_shares`` with ``export_share_basis: cap``).

The fork's constraint limits a *net* annual flow (the country's net flow into the
EU-wide oil pool, crude and products together), so the share is a net one too:

    share = (EU27 oil imports from the country - EU27 oil exports to it)
            / the country's oil production, summed over 2023 and 2024

* EU27 trade: Eurostat ``nrg_bal_c`` imports / exports (GWh NCV, siec ``O4000XBIO``:
  crude, NGL, feedstocks and products, without blended biofuels) of each EU27 country,
  split by partner with the shares of ``nrg_ti_oil`` / ``nrg_te_oil`` (thousand tonnes,
  same siec): the method of ``build_statistics_2025.supply_rows``;
* production: NO Eurostat ``nrg_bal_c`` ``PPRD`` ``O4000XBIO``; GB DESNZ DUKES 2026
  table 1.1, primary oils (crude + NGL), ktoe GCV x 0.95 (Eurostat stops GB in 2020).

The gross crude shares of ``data/fossil_export_shares.csv`` (EU27 crude imports /
production) ignore the products going back: for GB, the EU sends about 45 % of what it
buys back as products.

    python scripts/build_export_shares_net.py <data/statistics_2025> <out.csv>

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
SIEC = "O4000XBIO"


def eu_trade(data_dir: Path, partner: str, year: str) -> tuple[float, float]:
    """EU27 (imports from, exports to) ``partner`` [TWh NCV] in ``year``."""
    trade = data_dir / "eurostat_trade"
    bal = stats.read_eurostat(trade / "nrg_bal_c_pprd_imp_exp.tsv", [year])
    bal = bal.loc[(bal.unit == "GWH") & bal.geo.isin(EU27) & (bal.siec == SIEC)]
    out = []
    for flow, direction in (("IMP", "ti"), ("EXP", "te")):
        pt = stats.read_eurostat(trade / f"nrg_{direction}_oil.tsv", [year])
        pt = pt.loc[(pt.siec == SIEC) & (pt.unit == "THS_T")]
        with_p, total = stats._partner_values(pt, partner)
        energy = bal.loc[bal.nrg_bal == flow].groupby("geo").value.sum() / 1e3
        out.append(float((energy * (with_p / total.where(total > 0))).dropna().sum()))
    return out[0], out[1]


def production(data_dir: Path, country: str, year: str) -> float:
    if country == "GB":
        sheet = stats._dukes_sheet(data_dir / "dukes" / "DUKES_1.1.xlsx", int(year))
        return float(sheet.loc["Production", "Primary oils"]) * 0.95 * stats.TWH_PER_KTOE
    bal = stats.read_eurostat(data_dir / "eurostat_trade" / "nrg_bal_c_pprd_imp_exp.tsv",
                              [year])
    sel = bal.loc[(bal.unit == "GWH") & (bal.geo == country) & (bal.siec == SIEC)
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
        imp = exp = prod = 0.0
        for year in YEARS:
            i, e = eu_trade(a.data_dir, partner, year)
            imp, exp, prod = imp + i, exp + e, prod + production(a.data_dir, country, year)
        share = (imp - exp) / prod
        logging.info(f"{country}: EU27 imports {imp:.1f}, exports {exp:.1f}, production "
                     f"{prod:.1f} TWh ({'+'.join(YEARS)}): net share {share:.4f}")
        source = ("Eurostat nrg_bal_c IMP/EXP O4000XBIO x nrg_ti_oil/nrg_te_oil partner "
                  "shares (EU27) / " + ("DUKES 2026 table 1.1 primary oils x 0.95"
                                        if country == "GB" else "Eurostat nrg_bal_c PPRD"))
        rows.append({"country": country, "fuel": "oil", "share": round(share, 4),
                     "years": "-".join((YEARS[0], YEARS[-1])), "source": source})
    header = (
        "# Net share of a modelled non-PatEx country's oil that may flow into the EU "
        "(import_limits.export_shares, export_share_basis: cap).\n"
        "# (EU27 oil imports from the country - EU27 oil exports to it, crude + products, "
        "O4000XBIO) / its oil production, sum of 2023 and 2024.\n"
        "# Built by PATEX_PyPSA scripts/build_export_shares_net.py from "
        "data/statistics_2025 (README.txt there); method: docs/energy.md, \"GB / NO "
        "supply\".\n")
    a.out.write_text(header + pd.DataFrame(rows).to_csv(index=False))
    logging.info(f"{a.out} written")


if __name__ == "__main__":
    main()
