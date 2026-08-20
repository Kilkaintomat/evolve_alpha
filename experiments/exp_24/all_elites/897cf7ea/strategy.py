from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, CORR, RSQUARE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Volatility-normalized trend consistency
    # Use RSQUARE_T as a proxy for trend-following efficiency
    trend_consistency = RSQUARE_T(c, 20)
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    path_quality = trend_consistency / (parkinson_vol + 1e-9)

    # 4. Lead-lag Alpha: Capture liquidity-driven return propagation
    lead_lag = CORR(ret, mkt_ret.shift(1), 20)

    # 5. Macro Regime: Sign-based market trend filter to reduce multiplicative variance
    # Using a 60-day EMA direction to determine market regime sign
    regime_filter = SIGN(EMA(mkt_ret, 60))

    # 6. Raw Alpha Construction: Combine liquidity, flow, trend, and lead-lag
    # Additive structure helps preserve variance across disparate signal types
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.4 * RANK(abnormal_turnover)) + (1.0 * RANK(path_quality)) + (0.5 * RANK(lead_lag))
    raw_signal = raw_signal * regime_filter

    # 7. Final Smoothing: 60-day DECAYLINEAR to significantly lower turnover
    # Increased window to align with 10x turnover goal and improve recency fitness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return final cross-sectional rank
    return RANK(smoothed_signal)