from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Increased EMA span to 40 to enhance signal persistence and reduce noise
    c_s = EMA(c, 40)
    h_s = EMA(h, 40)
    l_s = EMA(l, 40)

    # Replaced mean reversion with a volatility-weighted TS_RANK-based reversal signal
    # TS_RANK helps capture relative price exhaustion more robustly across assets
    raw_rev = (c_s - TS_MEAN(c_s, 20)) / (TS_STD(c_s, 20) + 1e-12)
    mean_rev = TS_RANK(raw_rev, 40)
    
    # Stochastic trend indicator with 80-bar window to identify persistent price movement
    # 80-bar aligns better with hourly rebalancing frequency than 100-bar
    stoch = (c_s - TS_MIN(l_s, 80)) / (TS_MAX(h_s, 80) - TS_MIN(l_s, 80) + 1e-12)

    # Volume-weighted signal filter to dampen noise from low-liquidity assets
    v_norm = v / (TS_MEAN(v, 60) + 1e-12)
    
    # Combine signals using linear summation for stability
    # Applying RANK(v_norm) to the combined signal improves liquidity alignment
    raw_combined = RANK(mean_rev) + RANK(stoch) + RANK(v_norm)

    # Neutralize beta using a 30-bar window for responsive, regime-aligned residual estimation
    beta = REGBETA(raw_combined, mkt, 30)
    resid = raw_combined - beta.shift(1) * mkt

    # Final cross-sectional rank ensures neutral positioning and stable output distribution
    return RANK(resid)