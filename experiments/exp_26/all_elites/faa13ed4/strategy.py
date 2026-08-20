from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, EMA, TS_RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for vectorized cross-sectional computations.
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Price Decomposition: Overnight gaps combined with intraday trends.
    # Using logs for additive decomposition of returns.
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    trend = 0.4 * gap + 0.6 * intraday
    
    # 2. Adaptive Volatility & Volume Conviction:
    # Scaling the trend by conviction (abnormal volume) and limiting by trailing volatility.
    # Using 60-day windows to align with universe liquidity filters.
    vol_damp = TS_STD(trend, 60)
    abnormal_vol = v / (TS_MEAN(v, 60) + 1e-9)
    
    # 3. Liquidity/Microstructure refinement:
    # Incorporate liquidity-beta via volume-return correlation.
    # Higher conviction when volume matches trend direction.
    ret = c / c_prev - 1.0
    conviction = CORR(ret, v, 60)
    
    # 4. Composite Mechanism:
    # Blend microstructure trends with volume-based conviction.
    # EMA(60) smoothing ensures signal persistence and reduces turnover.
    raw_signal = EMA(trend * conviction * abnormal_vol, 60) / (vol_damp + 1e-9)
    
    # 5. Cross-sectional Ranking:
    # Return ZSCORE to standardize the ranking in the 50-stock cross-section.
    return ZSCORE(raw_signal)