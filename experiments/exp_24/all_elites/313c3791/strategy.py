from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and convert to daily returns for stationarity
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Residual Momentum: Beta-neutral returns to isolate alpha
    # Use 252-day window for robust beta estimation
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Microstructure: Normalized overnight gap (return-based)
    c_prev = c.shift(1)
    overnight_gap = RANK(np.log((o / (c_prev + 1e-9)).clip(0.9, 1.1)))

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    # Rolling OLS captures trend quality relative to intraday range risk
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Beta Friction: Amihud-proxy interaction
    # Capture sensitivity of returns to volume (microstructure friction)
    liquidity_friction = RANK(ret.abs() / (vol + 1e-9)) * RANK(turnover)

    # 5. Regime Filter: Market volatility-aware scaling
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(1.5 * mkt_ret.ewm(span=120, adjust=False).mean() / mkt_vol)

    # 6. Signal Synthesis: Weighted composite with long-memory decay
    # 360-day decay reduces turnover and focuses on structural signals
    raw_signal = (0.25 * DECAYLINEAR(RANK(res_ret), 360) + 
                  0.25 * DECAYLINEAR(overnight_gap, 360) + 
                  0.25 * DECAYLINEAR(trend_consistency, 360) - 
                  0.25 * DECAYLINEAR(liquidity_friction, 360)) * regime_mask
    
    # 7. Final Risk Adjustment: Parkison dampener
    # Penalizes high-volatility regimes to support long-only stability
    dampener = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))
    final_signal = raw_signal * dampener
    
    return RANK(final_signal)