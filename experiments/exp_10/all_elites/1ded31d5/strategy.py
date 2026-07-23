from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # скорректированные цены (даты x бумаги)
    # Calculate a lagged return similar to the 'echo' momentum from Parent 2.
    # This captures the intermediate past return (months 12..7) as the 'return' component for illiquidity.
    lagged_return = px.shift(126) / px.shift(252) - 1.0
    # Use the absolute value of the lagged return for the Amihud illiquidity calculation.
    # The denominator is the daily value traded, as in the original Amihud formula.
    # We protect against zero value to avoid division by zero, resulting in NaN for those cases.
    illiq_echo = lagged_return.abs() / panel["value"].unstack("secid").where(panel["value"].unstack("secid") > 0)
    # Rank the illiquidity factor cross-sectionally. Higher values indicate higher illiquidity.
    return RANK(illiq_echo)