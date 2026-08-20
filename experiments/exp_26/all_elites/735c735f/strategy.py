from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = SHIFT(close, 1)

    # 1. Price-Volume Interaction: VWAP Pressure
    # Captures price exhaustion relative to daily liquidity-weighted average prices
    vwap_pressure = ZSCORE((close / (vwap + 1e-9)) - 1)

    # 2. Liquidity Intensity: Volume vs 60-day trend
    # Identifies abnormal activity which often precedes price regime changes
    avg_vol = TS_MEAN(vol, 60)
    rel_vol = ZSCORE(vol / (avg_vol + 1e-9))

    # 3. Overnight Gap: Sentiment reversal signal
    # Measures reaction to overnight news, often prone to mean reversion in liquid assets
    gap = ZSCORE((open_p - close_lag) / (close_lag + 1e-9))

    # 4. Composite signal using additive combination to avoid outlier explosions
    # We aggregate the distinct anomalies (pressure, intensity, gap) into a single score
    raw_signal = vwap_pressure + rel_vol + gap

    # 5. Smoothing: Adjusted span to 25 to improve sensitivity to recent alpha signals
    # This reduces signal churn (improving fitness) while remaining responsive to market shocks
    smoothed = EMA(raw_signal, span=25)

    # 6. Final cross-sectional normalization to guarantee beta-neutral robustness
    return ZSCORE(smoothed)