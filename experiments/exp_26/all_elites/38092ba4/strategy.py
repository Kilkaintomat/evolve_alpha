from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for efficient cross-sectional calculation
    o = panel['open'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure Alpha: Intraday price pressure relative to range
    # Using Parkinson range volatility to normalize pressure signal
    log_range = np.log(hi / (lo + 1e-9))
    range_vol = (log_range ** 2).rolling(20).mean().pow(0.5)
    intraday_p = -1.0 * ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    scaled_p = intraday_p / (range_vol + 1e-9)
    
    # 2. Market Lead-Lag: capture systemic response delay
    # Using 20-bar window for persistent cross-sectional relationships
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 20)
    
    # 3. Liquidity filter: Rank-based gate to favor stable liquidity regimes
    # Replaces harmful multiplicative scaling with a smoother cross-sectional filter
    adv60 = TS_MEAN(val, 60)
    liquidity_gate = RANK(val / (adv60 + 1e-9))
    
    # 4. Composite signal with increased smoothing window to reduce turnover
    # Using 40-bar decay window (up from 10) to stabilize signal and lower churn
    combined = DECAYLINEAR(RANK(scaled_p), 40) + DECAYLINEAR(RANK(lead_lag), 40)
    
    # Apply rank-based liquidity filter as a scalar gate
    final_alpha = combined * liquidity_gate
    
    # Standard normalization for cross-sectional output
    return ZSCORE(final_alpha)