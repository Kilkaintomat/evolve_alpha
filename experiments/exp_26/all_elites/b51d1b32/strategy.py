from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK

def get_parkinson_vol(high, low, window=60):
    # Range-based risk measure provides more robust volatility estimates during intraday spikes
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Overnight gap and intraday momentum
    # Capturing binary regimes of information flow (close-to-open vs open-to-close)
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Conviction-based Trend: Intraday volume-price correlation
    # Higher correlation suggests institutional participation, lending signal strength
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday + overnight * -0.5) * conviction

    # 3. Adaptive Liquidity Conditioning
    # Prioritize names with increasing turnover shocks to reduce transaction friction
    turnover_shock = turnover / turnover.rolling(60).mean()
    liq_tilt = RANK(turnover_shock)

    # 4. Signal smoothing with optimized window
    # 45-bar window balances persistence against the need for recency (martin_recency)
    signal = DECAYLINEAR(raw_mom * liq_tilt, 45)
    
    # 5. Beta-neutralization for idiosyncratic alpha isolation
    # Removing market-linked returns keeps the factor focused on security-specific skill
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling
    # Using Parkinson risk-weighting to normalize alpha across the cross-section
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 60))
    final_alpha = neutral_alpha * vol_gate
    
    # Final cross-sectional normalization for the B2 projection mechanism
    return ZSCORE(final_alpha)