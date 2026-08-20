from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Price-Volume momentum core: Intraday mean reversion intensity
    # Range-based signal captures intraday volatility-adjusted price movement
    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)

    # 2. Add structural price-volume correlation component
    # Helps capture volume-confirmed momentum, reducing noise in the signal
    pv_corr = CORR(ret, v, 20)

    # 3. Volatility normalization to manage tail risk (martin_recency)
    # Divide by trailing 20-day std of returns to dampen high-volatility regimes
    vol_scaler = ret.rolling(20).std() + 1e-9
    
    # 4. Synthesize and smooth alpha
    # Combining range-based anomaly with PV correlation and normalizing by volatility
    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr)) / vol_scaler
    
    # 5. Adaptive smoothing to reduce excessive turnover
    # Increased window to 40 bars to lower rank autocorrelation and improve fitness
    smoothed_alpha = EMA(raw_alpha, 40)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)