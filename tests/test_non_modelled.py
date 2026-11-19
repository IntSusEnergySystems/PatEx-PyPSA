"""CO2 of inventory items without a flow in PyPSA-Eur (audit #10)."""

import pandas as pd
import pytest

from patex_pypsa.emissions import (
    AGRICULTURE,
    INVENTORY,
    NON_MODELLED_COLUMNS,
    OTHERS,
    non_modelled_co2,
)


def _tables():
    others = pd.DataFrame(
        {
            "Country": ["BE"] * 4 + ["DE"] * 2,
            "Years": [2021, 2021, 2040, 2040, 2021, 2040],
            "way-of-production": ["fugitive", "solid-fuel-manufacturing"] * 2
            + ["fugitive", "fugitive"],
            # CO2e: BE fugitive 2021 = 2 CO2 + 2 CH4 (as CO2e)
            OTHERS: [4.0, 1.0, 3.0, 0.5, 0.0, 0.0],
        }
    )
    agr = pd.DataFrame(
        {
            "Country": ["BE"] * 4,
            "Years": [2040] * 4,
            "gaes": ["CO2", "CO2", "CO2", "N2O"],
            "emission-type": ["3G-liming", "3H-urea-application", "energy-demand",
                              "3D-agricultural-soils-fertilizers"],
            AGRICULTURE: [0.3, 0.2, 5.0, 9.0],
        }
    )
    return {OTHERS: others, AGRICULTURE: agr}


INVENTORY_CO2 = pd.DataFrame(
    {
        "Country": ["BE", "BE", "DE"],
        "Years": [2021, 2021, 2021],
        "way-of-production": ["fugitive", "solid-fuel-manufacturing", "fugitive"],
        INVENTORY: [2.0, 1.0, 0.0],
    }
)


def test_co2_share_of_last_inventory_year_and_agriculture():
    out = non_modelled_co2(_tables(), INVENTORY_CO2, 2040)
    assert list(out.columns) == NON_MODELLED_COLUMNS
    # fugitive: CO2e 3.0 × CO2 share 2 / 4
    assert out.at["BE", "non-modelled co2 fugitive"] == pytest.approx(1.5)
    assert out.at["BE", "non-modelled co2 solid fuels"] == pytest.approx(0.5)
    # liming + urea only, not agricultural fuel combustion (in the model) or N2O
    assert out.at["BE", "non-modelled co2 agriculture"] == pytest.approx(0.5)
    assert out.loc["DE"].sum() == 0.0
