from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    l = panel['low'].unstack('secid')
    h = panel['high'].unstack('secid')

    # 1. Microstructure divergence: Price/VWAP captures mean-reversion
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Momentum: Captures session-specific sentiment shift
    intraday_trend = (c / o) - 1.0

    # 3. Overnight Gap: Structural sentiment shift from close to open
    gap = (o / c.shift(1)) - 1.0

    # 4. Volume-Return correlation: Distinguishes between liquidity-driven trends
    # Filtered by volume stability to avoid low-liquidity noise
    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
    ret_vol_corr = TS_CORR(ret, v, 20)
    
    # 5. Non-linear Liquidity Overlay: Penalize illiquidity using log-damping
    # Log transform reduces sensitivity to extreme liquidity outliers in daily data
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_weight = 1.0 / (np.log1p(ZSCORE(illiquidity) + 3.0))

    # 6. Integrated signal construction combining multi-channel microstructure data
    # Using ZSCORE for each component to maintain cross-sectional consistency
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(intraday_trend) + ZSCORE(gap)) * ret_vol_corr * vol_stability * liquidity_weight

    # 7. Persistence Enforcement: EMA-90 to control churn and turnover costs
    # Increased window to 90 bars following insight [turnover_reduction]
    smoothed_alpha = EMA(raw_signal, 90)

    # 8. Final cross-sectional ranking
    return RANK(smoothed_alpha)