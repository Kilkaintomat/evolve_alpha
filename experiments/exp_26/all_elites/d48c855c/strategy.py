from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: Intraday drift and VWAP-like pressure
    # Captured as price deviation from open, isolating session-specific conviction
    intra_drift = (c / o) - 1.0
    
    # 2. Dynamic Liquidity Conditioning (Z-score of Amihud illiquidity)
    # Normalizing illiquidity allows us to isolate stocks with structurally changing trading costs
    illiquidity = (ret.abs() / (val + 1e-9))
    liq_z = ZSCORE(illiquidity.rolling(60).median())
    
    # 3. Path Quality: Trailing 252-bar Calmar-style stabilization
    # Favouring names with consistent upward trends relative to their drawdown
    roll_max = c.rolling(252).max()
    mdd = (c - roll_max) / (roll_max + 1e-9)
    calmar_filter = (ret.rolling(252).mean() / (mdd.abs().rolling(252).mean() + 1e-9))
    
    # 4. Composite Alpha Generation
    # Combining drift with liquidity and trend-quality filters
    raw_alpha = intra_drift * (1.0 - 0.5 * liq_z) * RANK(calmar_filter)
    
    # 5. Signal Smoothing
    # Extended window (180) to reduce turnover while keeping structure intact
    smoothed_alpha = DECAYLINEAR(raw_alpha, 180)
    
    # 6. Beta-Neutralization
    # Remove market exposure via trailing 60-day beta
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
    
    # Final cross-sectional ranking
    return RANK(neutral_alpha)