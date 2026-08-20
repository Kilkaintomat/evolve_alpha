from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, REGBETA, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap to capture liquidity anomalies
    overnight_gap = np.log(o / (prev_c + 1e-9))
    gap_signal = SCALE(overnight_gap)

    # 2. Path Quality: Reactive trend consistency using 20-day Parkinson volatility
    # Extended window to 20 to reduce signal noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Residualized Volume-Weighted Momentum: Isolate stock-specific return persistence
    # Subtract market beta component to isolate idiosyncratic alpha
    momentum = (c / c.shift(60) - 1)
    beta = REGBETA(momentum, mkt_ret, 60)
    res_mom = momentum - beta.shift(1) * mkt_ret
    mom_weighted = res_mom * SCALE(vol.rolling(60).mean())

    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Combining components with SCALE for robustness
    raw_signal = (0.3 * SCALE(trend_consistency) + 0.4 * SCALE(mom_weighted) + 0.3 * gap_signal)

    # 6. Optimized Smoothing: 252-bar EMA to drastically reduce turnover
    # Use EMA to improve signal persistence and align with long-term decay
    persistence = EMA(raw_signal, 252)
    # Divide by 60-day return volatility to penalize recent high-volatility names
    ret_vol = ret.rolling(60).std() + 1e-9
    smoothed_signal = (persistence / ret_vol) * regime_mask

    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed_signal)