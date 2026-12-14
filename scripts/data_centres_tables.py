"""Data-centre electricity tables of ``patex.data_centers`` (fork ``data/``).

    python scripts/data_centres_tables.py <TYNDP2026_ETM_DASHBOARD.xlsx> \
        <jrc_eur31841_data_centres_2024.pdf> <out_dir>

Run in the fork's pixi env (pandas + openpyxl); needs ``pdftocairo`` (poppler).
Writes to ``out_dir`` (the fork's ``data/``):

``data_centres_tyndp2026.csv`` (country, scenario, year, twh)
    ENTSO-E / ENTSOG TYNDP 2026 Scenarios (draft, June 2026; CC BY 4.0), Energy Demand
    Dashboard, sheet ``data``: CATEGORY "Datacenters & ICT", ENERGY_CARRIER
    "Electricity" (SECTOR Buildings, SUBSECTOR Datacenters, final energy, TWh).

``data_centres_today.csv`` (country, twh, year, source)
    Electricity of data centres in 2022 per EU27 country: JRC (Kamiya & Bertoldi 2024,
    EUR 31841 EN, CC BY 4.0), Figure 2, read from the figure's vector bars (no table in
    the report): bar length against the 5-TWh gridlines. Checks: EU27 sum within the
    report's 45-65 TWh, DE about 15 and FR about 10 TWh (report text). Ireland: CSO
    metered consumption 2022 (5,270 GWh, official statistic) instead of the JRC estimate.
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

# order of the bars in JRC Figure 2 (top to bottom), PyPSA-Eur codes
JRC_COUNTRIES = [
    "DE", "FR", "NL", "IE", "IT", "SE", "ES", "PL", "BE", "DK", "AT", "FI", "CZ", "GR",
    "LU", "PT", "RO", "BG", "HU", "SK", "EE", "HR", "LT", "SI", "LV", "CY", "MT",
]
JRC_PAGE = 24  # PDF page of Figure 2
JRC_SOURCE = "JRC EUR 31841 EN (2024), Figure 2, 2022"
NATIONAL = {"IE": (5.270, "CSO Data Centres Metered Electricity Consumption 2024, Table 1, 2022")}
BAR_FILL = "rgb(0%, 26.699829%, 57.998657%)"
GRID_STROKE = "rgb(85.099792%, 85.099792%, 85.099792%)"
GRID_STEP_TWH = 5.0


def tyndp_table(xlsx: Path) -> pd.DataFrame:
    data = pd.read_excel(xlsx, sheet_name="data")
    sel = data[
        (data.CATEGORY == "Datacenters & ICT") & (data.ENERGY_CARRIER == "Electricity")
    ]
    if sel.duplicated(["COUNTRY", "SCENARIO", "YEAR"]).any():
        raise ValueError("TYNDP: several data-centre rows per country, scenario and year")
    if set(sel.UNIT) != {"TWh"}:
        raise ValueError(f"TYNDP: unexpected units {set(sel.UNIT)}")
    out = sel.rename(
        columns={"COUNTRY": "country", "SCENARIO": "scenario", "YEAR": "year", "values": "twh"}
    )[["country", "scenario", "year", "twh"]]
    return out.sort_values(["country", "scenario", "year"]).round({"twh": 6})


def jrc_table(pdf: Path) -> pd.DataFrame:
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "fig.svg"
        subprocess.run(
            ["pdftocairo", "-svg", "-f", str(JRC_PAGE), "-l", str(JRC_PAGE), str(pdf), str(svg)],
            check=True,
        )
        text = svg.read_text()
    bars = re.search(rf'fill="{re.escape(BAR_FILL)}" fill-opacity="1" d="([^"]+)"', text)
    # bars: 'M right top L right bottom L left bottom L left top Z', page coordinates
    rects = [tuple(map(float, r)) for r in re.findall(
        r"M ([\d.]+) ([\d.]+) L [\d.]+ [\d.]+ L ([\d.]+) [\d.]+", bars.group(1)
    )]
    grid = re.search(
        rf'stroke="{re.escape(GRID_STROKE)}"[^>]*d="([^"]+)" transform="matrix\(([^)]+)\)"', text
    )
    a, b, c, d, e, f = map(float, grid.group(2).split(","))
    # gridlines are horizontal in a rotated frame: page x = c * y + e
    grid_x = sorted(c * float(y) + e for y in re.findall(r"M [\d.]+ ([\d.]+) L", grid.group(1)))
    step = (grid_x[-1] - grid_x[0]) / (len(grid_x) - 1)
    zero = grid_x[0] - step  # gridlines at 5, 10, 15, 20 TWh; axis at 0
    if len(rects) != len(JRC_COUNTRIES):
        raise ValueError(f"JRC Figure 2: {len(rects)} bars, expected {len(JRC_COUNTRIES)}")
    twh = pd.Series(
        [(right - zero) / step * GRID_STEP_TWH for right, _, _ in rects], index=JRC_COUNTRIES
    )
    if not 45 <= twh.sum() <= 65 or abs(twh["DE"] - 15) > 1 or abs(twh["FR"] - 10) > 1:
        raise ValueError(f"JRC Figure 2: implausible reading (sum {twh.sum():.1f} TWh)")
    out = pd.DataFrame({"twh": twh.round(2), "year": 2022, "source": JRC_SOURCE})
    for ct, (value, source) in NATIONAL.items():
        out.loc[ct] = [value, 2022, source]
    out.index.name = "country"
    return out


if __name__ == "__main__":
    xlsx, pdf, out_dir = map(Path, sys.argv[1:4])
    tyndp = tyndp_table(xlsx)
    tyndp.to_csv(out_dir / "data_centres_tyndp2026.csv", index=False)
    today = jrc_table(pdf)
    today.to_csv(out_dir / "data_centres_today.csv")
    print(
        f"wrote {len(tyndp)} TYNDP rows ({tyndp.country.nunique()} countries), "
        f"{len(today)} countries today ({today.twh.sum():.1f} TWh)"
    )
