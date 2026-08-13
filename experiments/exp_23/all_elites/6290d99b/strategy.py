from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 2. Overnight Gap: Capture information diffusion
    gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Path-Quality: Parkinson volatility using 5/60 ratio for regime capture
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_ratio = parkinson.rolling(5).mean() / (parkinson.rolling(60).mean() + 1e-6)
    
    # 4. Residual Momentum: Use long-term DECAYLINEAR
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-Regime Filter: FX sensitivity (correlation between ret and USDRUB)
    fx_change = usdrub.pct_change()
    fx_corr = ret.rolling(60).corr(fx_change)
    # Sigmoid regime scaling to prevent extreme regime sensitivity
    fx_vol = fx_change.rolling(60).std()
    regime_adj = 1.0 / (1.0 + np.exp(-(fx_vol - 0.02) * 50))

    # 6. Composite Signal: Combine momentum, gap, and microstructure
    # Apply EMA smoothing to lower signal turnover and increase persistence
    raw_score = (momentum + 0.15 * gap - 0.1 * vwap_divergence + 0.2 * fx_corr) * regime_adj
    smoothed_signal = EMA(raw_score, 10)
    
    # 7. Final ranking focused on persistent components and penalizing erratic paths
    return RANK(smoothed_signal) - RANK(vol_ratio)