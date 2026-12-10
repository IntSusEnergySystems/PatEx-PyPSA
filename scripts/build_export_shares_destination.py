"""
Oil export shares of GB and NO to the EU (fork ``data/fossil_export_shares_destination.csv``,
``import_limits.export_shares`` with ``export_share_basis: surplus``).

    share = the country's oil exports going to the EU27 / its total oil exports,
            summed over 2023 and 2024

With the surplus basis the model lets a country send at most share x (its production cap
- its own oil use) into the EU-wide oil pool: the share says where its surplus goes
(the rest to the UK, Asia, the Americas, outside the model's EU). The statistics column
applies the same rule (``build_statistics_2025._market_rule``: surplus = net exports x
this share, 2024). Crude oil and products together (the model has one oil carrier).

* NO: its own declarations to Eurostat, ``nrg_te_oil`` (thousand tonnes, ``O4000``);
* GB (no Eurostat data since 2020): mirror, EU27 imports from GB (each country's
  ``nrg_bal_c`` imports of ``O4000XBIO`` x GB's tonne share in its ``nrg_ti_oil``) /
  GB's oil exports (DESNZ DUKES 2026 table 1.1, primary oils + petroleum products,
  ktoe GCV x 0.95).

    python scripts/build_export_shares_destination.py <data/statistics_2025> <out.csv>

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
YEARS = ["2023", "2024"]
#: model country -> Eurostat partner code
PARTNERS = {"GB": "UK", "NO": "NO"}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("data_dir", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = []
    for country, partner in PARTNERS.items():
        share = stats.export_share_to(a.data_dir, EU27, partner, "oil", YEARS)
        logging.info(f"{country}: share of its oil exports going to the EU27 "
                     f"({'+'.join(YEARS)}): {share:.4f}")
        source = ("Eurostat nrg_te_oil O4000, NO's declarations (thousand tonnes)"
                  if country == "NO" else
                  "mirror: EU27 nrg_bal_c IMP O4000XBIO x nrg_ti_oil partner shares / "
                  "DUKES 2026 table 1.1 exports of primary oils + petroleum products x 0.95")
        rows.append({"country": country, "fuel": "oil", "share": round(share, 4),
                     "years": "-".join((YEARS[0], YEARS[-1])), "source": source})
    header = (
        "# Share of a modelled non-PatEx country's oil exports that goes to the EU27 "
        "(import_limits.export_shares, export_share_basis: surplus: net flow into the EU "
        "<= share x (production cap - own use)).\n"
        "# Exports to the EU27 / total exports, crude oil and products, sum of 2023 and "
        "2024.\n"
        "# Built by PATEX_PyPSA scripts/build_export_shares_destination.py from "
        "data/statistics_2025 (README.txt there); method: docs/energy.md, \"GB / NO "
        "supply\".\n")
    a.out.write_text(header + pd.DataFrame(rows).to_csv(index=False))
    logging.info(f"{a.out} written")


if __name__ == "__main__":
    main()
