from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, DECAYLINEAR, TS_SUM, TS_RANK, TS_CORR, TS_STD

def get_parkinson_vol(high, low, window=60):
    # Parkinson Volatility uses high/low ranges to estimate price volatility without noise from overnight gaps
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Decomposition: Capture overnight vs intraday momentum components
    # Overnight gap vs intraday drift provides independent alpha sources
    overnight = (o / c.shift(1)) - 1.0
    intraday = (c / o) - 1.0
    gap_mismatch = np.sign(overnight) * -np.sign(intraday)
    
    # 2. Volume-trend correlation: Identify conviction-driven moves using rank-based correlation
    conviction = TS_CORR(RANK(intraday), RANK(v), 20)
    raw_mom = (intraday + overnight) * conviction * (1.0 + gap_mismatch)

    # 3. Refined Liquidity conditioning with volatility regime filter
    # Only tilt when market is not overly volatile to avoid noise accumulation
    mkt_vol_regime = TS_STD(mkt, 60)
    vol_regime_gate = 1.0 / (1.0 + RANK(mkt_vol_regime))
    adv_ratio = v / EMA(v, 60)
    liq_tilt = (1.0 / (1.0 + RANK(adv_ratio))) * vol_regime_gate

    # 4. Signal smoothing (60-bar window)
    # Extended window to 60 bars to reduce turnover and increase signal persistence
    signal = DECAYLINEAR(raw_mom * liq_tilt, 60)
    
    # 5. Beta-neutralization using weighted regression window
    # Averaging short and medium windows to stabilize beta estimates
    beta_short = REGBETA(ret, mkt, 20)
    beta_long = REGBETA(ret, mkt, 120)
    beta = 0.5 * beta_short + 0.5 * beta_long
    neutral_alpha = signal - (beta.shift(1) * mkt)
    
    # 6. Volatility-relative scaling
    p_vol = get_parkinson_vol(h, l, 60)
    vol_gate = 1.0 / (1.0 + TS_RANK(p_vol, 63))
    final_alpha = neutral_alpha * vol_gate
    
    # Cross-sectional ZSCORE to ensure consistent ranking output
    return ZSCORE(final_alpha)