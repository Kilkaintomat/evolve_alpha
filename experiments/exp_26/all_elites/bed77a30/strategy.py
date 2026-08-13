from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorization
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
    # Measures reaction to overnight news, often prone to mean reversion
    gap = ZSCORE((open_p - close_lag) / (close_lag + 1e-9))

    # 4. Composite signal using multiplicative interaction
    # By multiplying, we ensure the signal is only active when all components align.
    # Using ZSCORE on each allows them to be on a comparable scale before scaling.
    raw_signal = vwap_pressure * rel_vol * gap

    # 5. Smoothing: Increased span to 60 to significantly reduce signal turnover
    # This aligns with the turnover_optimization insight by prioritizing stability.
    smoothed = EMA(raw_signal, span=60)

    # 6. Final cross-sectional normalization to guarantee beta-neutral robustness
    return ZSCORE(smoothed)