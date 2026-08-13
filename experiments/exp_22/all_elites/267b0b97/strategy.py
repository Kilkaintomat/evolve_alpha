from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, WMA_CN, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Parkinson Range Volatility (High/Low) to proxy path efficiency
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    # Divergence between fast-window (5) and slow-window (60) volatility captures microstructure stress
    vol_div = EMA(park, 5) - EMA(park, 60)

    # 2. Overnight Sentiment: Filtering gaps by relative trading intensity
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Liquidity/Microstructure: Price vs VWAP deviation
    liq_dev = (c / vwap) - 1.0

    # 4. Amihud Filter: Condition signal by liquidity to minimize noise in small caps
    amihud = ret.abs() / val
    liq_filter = 1.0 / (1.0 + ZSCORE(TS_MEAN(amihud, 20)))

    # 5. Composite signal creation using diverse indicators
    # Combining range-divergence, filtered-gaps, and liquidity pressure
    raw_signal = (ZSCORE(-0.8 * vol_div) + ZSCORE(overnight_sentiment) + ZSCORE(-0.5 * liq_dev)) * liq_filter
    
    # Volatility normalization to ensure cross-sectional stationarity
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 6. Smoothing: Increase window to 40-bar WMA to reduce turnover and suppress high-freq noise
    smoothed_signal = WMA_CN(scaled_signal, 40)

    # 7. Final cross-sectional ranking
    return RANK(smoothed_signal)