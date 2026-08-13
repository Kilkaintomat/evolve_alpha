from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, SIGNEDPOWER

def get_parkinson_vol(high, low, window=60):
    # Range-based volatility avoids close-to-close noise while capturing intraday risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for signal construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Decomposition
    # Overnight gap mean-reversion captures overreaction patterns
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    
    # 2. Conviction Mechanism: Volume-weighted lead-lag correlation
    # Filters price direction using volume conviction
    conviction = CORR(intraday, v, 20)
    raw_mom = (intraday - (0.5 * overnight)) * conviction

    # 3. Liquidity conditioning via Amihud estimation
    # Filters out names with high price-impact to improve tradability
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_tilt = 1.0 / (1.0 + RANK(amihud))

    # 4. Long-term smoothing to reduce signal churn
    # 150-bar decay maximizes persistence and minimizes turnover cost
    signal = DECAYLINEAR(raw_mom * liq_tilt, 150)
    
    # 5. Adaptive Beta-neutralization
    # 30-day window enables faster adaptation to idiosyncratic alpha regimes
    beta = REGBETA(ret, mkt, 30)
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Adaptive Volatility Scaling
    # Non-linear power transform on volatility rank disproportionately penalizes high-risk assets
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + SIGNEDPOWER(TS_RANK(p_vol, 60), 2))
    final_alpha = neutral_alpha * vol_gate
    
    # Standardize result cross-sectionally for stable ranking output
    return ZSCORE(final_alpha)