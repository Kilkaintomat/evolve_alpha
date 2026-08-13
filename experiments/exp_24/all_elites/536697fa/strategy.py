from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Brent price for macro-tilt

    # 1. Microstructure: Intraday range-based mean reversion intensity
    # Captured via high-low range normalized by volume to identify micro-liquidity friction
    range_sig = ((h + l) / 2 - (h.shift(1) + l.shift(1)) / 2) * (h - l) / (v + 1e-9)

    # 2. Structural Confirmation: Price-Volume Correlation
    # Measures if price moves are sustained by volume to reduce signal-churn from noise
    pv_corr = CORR(ret, v, 20)

    # 3. Macro Tilt: Beta to Brent oil moves
    # Introduces an exogenous macro factor for style diversification
    brent_ret = brent.pct_change(1)
    macro_tilt = TS_CORR(ret, brent_ret, 60)

    # 4. Tail Risk: Parkinson-Vol normalized liquidity penalty
    # Parkinson range provides a more robust intra-day vol measure than return std
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    amihud_penalty = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    vol_scaler = parkinson * (1.0 + amihud_penalty)
    
    # 5. Signal Synthesis
    # Combine microstructure, volume confirmation, and macro-tilt, then adjust for risk
    raw_alpha = (range_sig * (1.0 + 0.5 * pv_corr) + 0.2 * macro_tilt) / (vol_scaler + 1e-9)
    
    # 6. Adaptive Smoothing: Extended EMA to 60 bars
    # Smoothing window increased to stabilize ranks and reduce turnover penalty
    smoothed_alpha = EMA(raw_alpha, 60)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)