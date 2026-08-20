from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, TS_MIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Institutional liquidity shock detection
    turnover_mean = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (turnover_mean + 1e-9)

    # 3. Amihud Liquidity Measure: |Ret| / Value for liquidity penalty
    amihud = abs(ret) / (val + 1e-6)

    # 4. Path Quality: Volatility-normalized distance to 20-day low
    parkinson_vol = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9)) ** 2
    dist_to_low = ((c / (TS_MIN(low, 20) + 1e-9)) - 1.0) / (parkinson_vol + 1e-9)

    # 5. Macro Regime: Market trend filter based on 60-day EMA direction
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_filter = 10.0 * mkt_ema_fast

    # 6. Raw Alpha Construction: Include Amihud as diversity mechanism
    # Combine friction, flow, and mean-reversion with regime filtering
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (-0.3 * RANK(amihud)) + (1.0 * RANK(dist_to_low))
    raw_signal = raw_signal * regime_filter

    # 7. Smoothing: 30-day DECAYLINEAR to improve stability and reduce turnover costs
    # Increased window from 12 to 30 to lower signal churn
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # Return cross-sectional rank for execution
    return RANK(smoothed_signal)