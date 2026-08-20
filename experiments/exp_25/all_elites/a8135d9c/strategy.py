from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    t_turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: VWAP divergence with SIGNEDPOWER
    # Captured as a non-linear signal to emphasize extreme mispricings
    divergence = (c - vw) / (vw + 1e-9)
    divergence_signal = SIGNEDPOWER(divergence, 1.5)

    # 2. Macro-Conditioning: Relative Strength to USDRUB trend
    # Capture regime sensitivity using 60-bar trend beta
    macro_sens = REGBETA(divergence, usdrub, 60)
    
    # 3. Liquidity Gate: Suppress signals during extreme illiquidity
    # Using turnover ratio to weight/filter the alpha signal
    liquidity_filter = TS_MEAN(t_turnover, 20)

    # 4. Construct Residual Alpha
    # Combine macro-sensitive signal with liquidity gate
    raw_signal = divergence_signal * macro_sens * liquidity_filter
    
    # Filter out systematic beta exposure to isolate stock-specific alpha
    beta_est = REGBETA(raw_signal, mkt, 250)
    residual = raw_signal - (beta_est.shift(1) * mkt)

    # 5. Smoothing: Use 120-bar EMA to reduce turnover cost
    # This forces the signal to prioritize persistent alpha over daily jitters
    smoothed = EMA(residual, 120)

    # 6. Output: ZSCORE for stable ranking
    return ZSCORE(smoothed)