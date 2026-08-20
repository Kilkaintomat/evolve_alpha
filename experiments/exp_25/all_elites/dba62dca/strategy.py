from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure analysis
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Intraday Microstructure: VWAP divergence
    # Measures price pressure relative to the daily volume-weighted average
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Overnight Mechanism: Gap returns
    # Capture overnight information not reflected in intraday VWAP
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 3. Parkinson Volatility normalization
    # Use high-low range to dampen noisy, high-volatility price moves
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
    
    # 4. Signed Volume-Return Correlation
    # Differentiates between bullish/bearish conviction using local flow
    vol_conviction = TS_CORR(ret, v, 20)
    
    # 5. Integrated Signal Construction
    # Combining VWAP pressure and overnight gaps with conviction-based scaling
    # Parkinson vol dampens volatility spikes to improve tail risk
    raw_signal = (price_pressure + gap) * vol_conviction / (EMA(parkinson_vol, 60) + 1e-9)

    # 6. Persistence Optimization: 45-day EMA
    # Reduces turnover while keeping the factor responsive to market changes
    smoothed_alpha = EMA(raw_signal, 45)

    # 7. Final ranking for cross-sectional stability
    return RANK(smoothed_alpha)