from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Parkinson Range Volatility (High/Low) to proxy path efficiency
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    # Divergence between fast-window and slow-window volatility captures microstructure stress
    vol_div = EMA(park, 5) - EMA(park, 60)

    # 2. Overnight Sentiment: Filtering gaps by relative trading intensity to isolate institutional flow
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    # interaction filters out retail-dominated gaps (low relative volume)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Liquidity Pressure: Price vs VWAP as an indicator of order-book imbalance
    vwap = panel['vwap'].unstack('secid')
    liq_dev = (c / vwap.replace(0, np.nan)) - 1.0

    # 4. Composite signal creation using diverse indicators
    # Combining range-divergence, filtered-gaps, and liquidity pressure to break style correlation
    raw_signal = ZSCORE(-0.8 * vol_div) + ZSCORE(overnight_sentiment) + ZSCORE(-0.5 * liq_dev)
    
    # Volatility normalization to ensure cross-sectional stationarity
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 5. Smoothing with faster decay to reduce IC decay and improve responsiveness
    smoothed_signal = DECAYLINEAR(scaled_signal, 5)

    # 6. Cross-sectional ranking for the final long-only book format
    return RANK(smoothed_signal)