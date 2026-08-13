from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Path Quality: Volatility-normalized distance to 20-day low
    # Using Parkinson volatility to scale the dispersion measure
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)

    # 4. Macro Regime: Market trend filter based on 60-day EMA direction
    # Using linear scaling instead of tanh to prevent signal saturation
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_filter = 10.0 * mkt_ema_fast

    # 5. Raw Alpha Construction: Additive components to preserve signal variance
    # Combining liquidity risk (spread), institutional flow (turnover), and mean-reversion (dist)
    raw_signal = (-0.5 * RANK(cs_spread)) + (-0.5 * RANK(abnormal_turnover)) + (1.0 * RANK(dist_to_low))
    raw_signal = raw_signal * regime_filter

    # 6. Final Smoothing: 12-day DECAYLINEAR to improve agility and reduce turnover
    # 12-day window balances responsiveness with turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 12)

    # Return cross-sectional rank for execution
    return RANK(smoothed_signal)