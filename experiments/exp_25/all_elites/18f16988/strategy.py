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

    # 1. Microstructure: Price/VWAP divergence captures intraday mean-reversion signals
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Gap: Structural sentiment shift from close to open
    gap = (o / c.shift(1) - 1.0)

    # 3. Volume-Return correlation: Distinguishes between liquidity-driven trends vs pressure
    # Filtered by volume stability to avoid low-liquidity noise
    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
    ret_vol_corr = TS_CORR(ret, v, 20)
    
    # 4. Amihud Liquidity Overlay: Penalize illiquidity to reduce execution costs
    # High range/value ratio indicates higher microstructure friction
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_weight = 1.0 - ZSCORE(illiquidity)

    # 5. Integrated signal construction combining multi-channel microstructure data
    # Using ZSCORE for each component to maintain cross-sectional consistency
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(gap)) * ret_vol_corr * vol_stability * liquidity_weight

    # 6. Persistence Enforcement: EMA-45 to provide stability and turnover control
    # 45-day window balances responsiveness against the high churn of shorter signals
    smoothed_alpha = EMA(raw_signal, 45)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_alpha)