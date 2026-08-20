from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence
    divergence = (c - vw) / (vw + 1e-9)
    
    # 2. Refined Liquidity Gate: Combine turnover ratio with Amihud proxy
    # Amihud (abs ret / value) penalizes illiquid, high-slippage moves
    amihud = (np.abs(ret) / (val + 1e-9)).rolling(60).mean()
    liquidity_gate = (t / (TS_MEAN(t, 60) + 1e-9)) / (amihud + 1e-9)
    
    # 3. Macro-Conditioning: Non-linear sensitivity to USDRUB trend
    macro_sens = REGBETA(divergence, usdrub, 60)
    macro_interaction = SIGNEDPOWER(macro_sens, 1.5)
    
    # 4. Signal construction with non-linear interaction
    raw_signal = divergence * liquidity_gate * macro_interaction
    
    # 5. Faster Beta-Neutralization (60-day) for rapid regime tracking
    beta_est = REGBETA(raw_signal, mkt, 60)
    residual = raw_signal - (beta_est.shift(1) * mkt)
    
    # 6. Improved Persistence: Faster EMA (10-bar) to capture shorter-term alpha
    # Reduces lag while maintaining enough stability to meet turnover targets
    smoothed = EMA(residual, 10)
    
    # 7. Final ranking for cross-sectional stability
    return RANK(smoothed)