from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Volumes in shares
    close = panel["close"].unstack("secid") # Raw close price

    # Define tunable window parameters
    vwap_delta_ema_window = 10 # Tunable window for the original VWAP delta EMA
    close_vwap_ema_window = 20 # Tunable window for the new close/vwap factor EMA

    # --- Original Factor: Smoothed Volume-Weighted VWAP Delta ---
    # Calculate the daily change in VWAP, multiplied by volume
    # This captures the 'force' behind price movements, giving more weight to high-volume days.
    vwap_delta_weighted = (vwap - SHIFT(vwap, 1)) * volume

    # Smooth the volume-weighted VWAP delta using an Exponential Moving Average (EMA)
    # The window is now tunable to optimize for stable trends.
    smoothed_vwap_delta = EMA(vwap_delta_weighted, vwap_delta_ema_window)

    # --- New Factor: Close/VWAP Ratio Weighted by Log Volume ---
    # This factor aims to capture the relative strength of the closing price compared to VWAP,
    # scaled by the logarithm of volume to account for trading activity. A higher ratio on high volume
    # might indicate sustained buying pressure.
    # Adding 1 to volume before log to handle zero volumes gracefully and avoid -inf.
    close_vwap_ratio_vol = (close / vwap) * LOG(volume + 1)
    # Smooth this new factor using an EMA to filter noise and identify a more stable trend.
    smoothed_close_vwap_ratio_vol = EMA(close_vwap_ratio_vol, close_vwap_ema_window)


    # --- Factor Combination ---
    # Normalize factors using ZSCORE to put them on a comparable scale.
    normalized_smoothed_vwap_delta = ZSCORE(smoothed_vwap_delta)
    normalized_smoothed_close_vwap_ratio_vol = ZSCORE(smoothed_close_vwap_ratio_vol)

    # Combine the normalized factors additively.
    # The original factor's directional assumption was potentially harmful, so blending it
    # with a new factor may mitigate this risk. We're still using the negative of the original
    # smoothed_vwap_delta, but its impact is now balanced by the new factor.
    combined_factor = -normalized_smoothed_vwap_delta + normalized_smoothed_close_vwap_ratio_vol

    # Rank the combined factor cross-sectionally to get the final signal.
    # The aim is that a higher rank corresponds to a stronger expected positive performance.
    return RANK(combined_factor)