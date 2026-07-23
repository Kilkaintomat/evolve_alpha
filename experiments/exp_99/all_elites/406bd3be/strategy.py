from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant price and volume data
    close = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vwap = panel["vwap"].unstack("secid")          # Volume-weighted average price
    value = panel["value"].unstack("secid")        # Ruble turnover (volume * price)

    # Calculate 20-day correlation between price (adj_close) and value
    # Using adj_close as a primary price indicator for long-term trends
    # Using value as a more robust measure of trading activity than raw volume
    corr_close_value = TS_CORR(close, value, 20)

    # Calculate 20-day correlation between vwap and value
    # VWAP is often considered a better representation of average transaction price
    corr_vwap_value = TS_CORR(vwap, value, 20)

    # Combine the two correlation signals. Averaging them provides a more robust signal
    # The original factor was -correlation, so we maintain this direction implicitly by inverting the combined correlation
    combined_corr = - (corr_close_value + corr_vwap_value) / 2.0

    # Apply ZSCORE normalization to the combined correlation to standardize values cross-sectionally
    # This helps in creating a more comparable ranking across different securities
    zscored_factor = ZSCORE(combined_corr)

    # Rank the z-scored factor to generate the final alpha signal
    # Higher values of the factor should correspond to higher expected returns
    return RANK(zscored_factor)