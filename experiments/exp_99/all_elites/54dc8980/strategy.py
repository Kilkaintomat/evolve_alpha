from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT, REGBETA, TS_SUM, ZSCORE, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Volumes in shares
    value = panel["value"].unstack("secid") # Ruble turnover on the bar

    # --- New Factor: Value-to-VWAP Ratio ---
    # This factor aims to capture shifts in the market's willingness to 'pay' for volume.
    # A rising ratio suggests higher value turnover relative to volume-weighted average price,
    # potentially indicating stronger demand or higher quality of recent trading activity.
    
    # Calculate short-term cumulative value. Using log to normalize magnitude across securities.
    short_term_value = LOG(TS_SUM(value, 20)) # 20-day cumulative log value

    # Calculate long-term cumulative VWAP-multiplied volume (proxy for total price paid for volume).
    # This is effectively the total 'rubles traded' over the period, also logged for normalization.
    long_term_vwap_value = LOG(TS_SUM(vwap * volume, 60)) # 60-day cumulative log (VWAP * Volume)

    # Calculate the ratio of short-term value to long-term VWAP-value.
    # This ratio indicates whether recent trading activity (by value) is increasing relative to
    # the historical total 'cost' of traded volume.
    value_to_vwap_ratio = short_term_value / long_term_vwap_value

    # Smooth the factor using an Exponential Moving Average (EMA) to reduce noise and emphasize trends.
    # A 20-day EMA is chosen for a 'slow and smooth' signal, aligning with known successful factors.
    smoothed_value_to_vwap = EMA(value_to_vwap_ratio, 20)

    # Z-score the smoothed factor cross-sectionally to standardize its distribution.
    normalized_factor = ZSCORE(smoothed_value_to_vwap)

    # Final cross-sectional ranking to produce the alpha factor.
    # Applying final Rank to ensure output is a valid cross-sectional ranking with consistent distribution.
    return RANK(normalized_factor)