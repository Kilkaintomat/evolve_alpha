from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (multi-scale horizon)
    # Captures liquidity friction across different regimes
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Vol-of-Vol: Parkinson Range Volatility (20-day)
    # Captures tail risk and volatility clustering instead of just price impact
    parkinson = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_of_vol = TS_STD(parkinson, 20)

    # 4. Path Quality: Volatility-normalized distance to 20-day low
    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson + 1e-9)

    # 5. Macro Regime: Market trend filter using multi-scale EMA spread
    # 20/120 spread provides better dynamic adaptation than a fixed 60-day EMA
    mkt_ema_fast = EMA(mkt_ret, 20)
    mkt_ema_slow = EMA(mkt_ret, 120)
    regime_filter = 10.0 * (mkt_ema_fast - mkt_ema_slow)

    # 6. Raw Alpha Construction: Combine friction, flow, and tail-risk signals
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (-0.3 * RANK(vol_of_vol)) + (1.0 * RANK(dist_to_low))
    raw_signal = raw_signal * regime_filter

    # 7. Smoothing: Increase DECAYLINEAR window to 90 to lower signal turnover
    # This reduces churn costs and stabilizes the execution strategy
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # Return final cross-sectional rank
    return RANK(smoothed_signal)