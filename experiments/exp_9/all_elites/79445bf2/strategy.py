from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Tunable parameter for the EMA window of the VWAP delta factor.
    # This allows for optimization of smoothing to capture trends more effectively.
    smoothed_vwap_delta_ema_window = 10

    # Unstacking necessary columns for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Volumes in shares
    open_px = panel["open"].unstack("secid") # Daily open price
    close_px = panel["close"].unstack("secid") # Daily close price

    # Calculate the daily change in VWAP, multiplied by volume
    # This captures the 'force' behind price movements, giving more weight to high-volume days.
    vwap_delta_weighted = (vwap - SHIFT(vwap, 1)) * volume

    # Smooth the volume-weighted VWAP delta using an Exponential Moving Average (EMA)
    # A tunable EMA window helps filter noise and identify a more stable trend.
    smoothed_vwap_delta = EMA(vwap_delta_weighted, smoothed_vwap_delta_ema_window)

    # --- New Factor: Overnight vs Intraday Return Ratio ---
    # This factor captures the relative strength of overnight vs. intraday returns using a ratio.
    # A ratio is used instead of a simple difference to capture a more nuanced interaction.
    # Calculate the overnight return: (today's open - yesterday's close) / yesterday's close
    overnight_return = (open_px - SHIFT(close_px, 1)) / SHIFT(close_px, 1)
    # Calculate the intraday return: (today's close - today's open) / today's open
    intraday_return = (close_px - open_px) / open_px
    # Calculate the ratio, handling division by zero by replacing infinities with NaN
    # and filling NaNs with 1 to avoid extreme values. A ratio > 1 implies stronger overnight.
    overnight_intraday_ratio = (overnight_return / intraday_return).replace([float('inf'), -float('inf')], float('nan')).fillna(1.0)

    # --- Factor Combination ---
    # The factor assumes that a negative smoothed volume-weighted price change (i.e., price drops on high volume)
    # might be a bullish signal. We rank the negative of this smoothed signal.
    # Normalize the smoothed VWAP delta to combine effectively.
    normalized_smoothed_vwap_delta = ZSCORE(-smoothed_vwap_delta)

    # Normalize the overnight/intraday ratio factor
    normalized_overnight_intraday_ratio = ZSCORE(overnight_intraday_ratio)

    # Combine the two normalized factors. Weights are set to 1.0 initially for simplicity but are tunable.
    # A new tunable weight and decay window are added for the overnight/intraday ratio factor.
    w_vwap_delta = 1.0 # Tunable weight for the VWAP delta factor
    w_overnight_intraday_ratio = 1.0 # Tunable weight for the new overnight/intraday ratio factor
    decay_overnight_intraday_ratio = 10 # Tunable decay window for the new factor

    combined_factor = (
        w_vwap_delta * normalized_smoothed_vwap_delta + 
        w_overnight_intraday_ratio * EMA(normalized_overnight_intraday_ratio, decay_overnight_intraday_ratio)
    )

    # Rank the combined factor cross-sectionally to get the final signal
    return RANK(combined_factor)