from __future__ import annotations
import pandas as pd
from helper import EMA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking liquid data fields for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Divergence: how far the close is from the vwap (reversal signal)
    divergence = (c - v) / c

    # Vol-weighting liquidity: check if price movement is supported by high relative value trade
    liquidity_factor = val / (vol + 1e-9)
    
    # Raw signal: price reversal conditioned by participation
    raw_signal = divergence * liquidity_factor

    # Smoothing: apply EMA(10) to reduce daily noise and turnover penalty
    # This forces persistence in the signal, keeping the book churn manageable
    smoothed_signal = EMA(raw_signal, 10)

    # Trend Filter: ensure we only mean-revert when the 252-day trend is neutral/supportive
    # We use the sign of the long-term return to avoid fighting powerful macro trends
    trend = EMA(ret, 252)
    trend_filter = SIGN(-trend) # Revert against the long-term trend

    # Combine: persistent signal with trend-sensitive bias
    # The final signal is a volume-weighted, smoothed reversal factor
    factor = smoothed_signal * trend_filter

    return factor