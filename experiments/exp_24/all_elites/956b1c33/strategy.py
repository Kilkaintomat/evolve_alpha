from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (log distance)
    # Rank helps normalize the gap across the cross-section
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Parkinson trend consistency
    # Use 30-day window to capture slightly longer-term trend stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(30, min_periods=15).mean()
    trend_consistency = RANK(RSQUARE_T(c, 30) / (parkinson + 1e-9))

    # 3. Microstructure Anomaly: Liquidity-Beta
    # Capture microstructure friction; rank-based approach to control for volatility
    amihud = (ret.abs() / (vol + 1e-9))
    liquidity_anomaly = RANK(amihud) * RANK(turnover)

    # 4. Residualized Momentum
    # Use 60-day REGBETA for more dynamic beta neutralization
    beta = REGBETA(ret, mkt_ret, 60)
    mom_raw = (c / c.shift(60) - 1)
    mom_res = mom_raw - (beta.shift(1) * mkt_ret)
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK(mom_res * RANK(vol_ma))

    # 5. Signal Synthesis
    # Balanced weights to avoid over-reliance on a single anomaly
    raw_signal = (0.25 * trend_consistency + 0.35 * mom_weighted + 0.20 * gap_signal - 0.20 * liquidity_anomaly)

    # 6. Persistence Optimization: Multi-resolution smoothing
    # Combine two EMA scales to suppress noise while maintaining trend alignment
    smoothed_signal = 0.6 * EMA(raw_signal, 120) + 0.4 * EMA(raw_signal, 240)

    # 7. Adaptive Adjustment: Regime-aware scaling
    # Use 60-day market volatility to dampen signals during stressed periods
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    ret_vol = ret.rolling(60).std() + 1e-9
    final_signal = (smoothed_signal / ret_vol) * np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # Return the ranked signal for the long-only portfolio allocator
    return RANK(final_signal)