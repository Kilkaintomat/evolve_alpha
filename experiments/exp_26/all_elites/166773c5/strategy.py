from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_SUM, REGBETA, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility provides a noise-reduced estimate of intraday price dispersion
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Component Alpha: Gap-mismatch reversal signal
    # Captured as overnight gap vs intraday drift divergence
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Liquidity-adjusted volume momentum
    # Filtered by turnover to ensure alpha is derived from liquid, institutional-conviction stocks
    vol_momentum = TS_SUM(ret * v, 20) / (TS_SUM(v, 20) + 1e-9)
    raw_alpha = (intraday + gap_mismatch * 2.0) * vol_momentum * (1.0 - RANK(turnover))

    # 3. Smoothing: 252-bar decay window for high persistence and low turnover
    # Longer window slows signal churn effectively
    signal = DECAYLINEAR(raw_alpha, 252)
    
    # 4. Beta-neutralization: 20-bar window for faster beta adaptation
    # Improves responsiveness to market regime shifts
    beta = REGBETA(ret, mkt, 20)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 5. Parkinson Volatility gating
    # Scale alpha by inverse volatility to prioritize stable, high-conviction signals
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional RANK for B2 projection
    return RANK(final_alpha)