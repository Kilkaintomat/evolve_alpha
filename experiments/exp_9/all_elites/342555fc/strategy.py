from __future__ import annotations

import pandas as pd

from helper import EMA, RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary columns for cross-sectional operations
    vwap = panel["vwap"].unstack("secid")  # Volume-weighted average price
    volume = panel["volume"].unstack("secid")  # Volumes in shares

    # Calculate the daily change in VWAP, multiplied by volume
    # This captures the 'force' behind price movements, giving more weight to high-volume days.
    vwap_delta_weighted = (vwap - SHIFT(vwap, 1)) * volume

    # Smooth the volume-weighted VWAP delta using an Exponential Moving Average (EMA)
    # A 10-day EMA helps to filter out short-term noise and identify a more stable trend
    # This addresses the need for a more robust signal than simple daily changes.
    smoothed_vwap_delta = EMA(vwap_delta_weighted, 10)

    # The factor assumes that a negative smoothed volume-weighted price change (i.e., price drops on high volume)
    # might be a bullish signal (e.g., capitulation or strong selling exhaustion).
    # We rank the negative of this smoothed signal to align higher values with potentially stronger future returns.
    return RANK(-smoothed_vwap_delta)