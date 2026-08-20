from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, EMA, ZSCORE, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Structural Trend Consistency (Linearity)
    # Using a 20-day window to capture persistent trends rather than fast 10-bar noise
    trend_consistency = RSQUARE_T(close, 20)

    # 2. Price-Volume Momentum Interplay
    # Capture flow conviction: ratio of volume relative to VWAP deviation
    # This isolates liquidity-supported trends from noise
    volume_flow = volume / (1e-9 + (close - vwap).abs())
    flow_signal = ZSCORE(volume_flow.rolling(20).mean())

    # 3. Composite Signal
    # Combine trend linearity with volume flow conviction
    raw_signal = ZSCORE(trend_consistency) * flow_signal

    # 4. Volatility Normalization
    # Scale by realized volatility to suppress signals during unstable market regimes
    vol_adj = TS_STD(ret, 20) + 1e-9
    norm_signal = ZSCORE(raw_signal) / vol_adj

    # 5. Smoothing and Ranking
    # Use EMA(20) to enforce rank persistence and reduce turnover cost
    # RANK ensures distributional stability for B2 projection
    final_signal = EMA(norm_signal, 20)
    return RANK(final_signal)