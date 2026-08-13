from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, RSQUARE_T, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure component: Amihud liquidity-risk (abs_ret / value)
    # This captures the price impact of trading, acting as a proxy for liquidity risk.
    amihud = ZSCORE(ret.abs() / (val + 1e-9))

    # 2. Path quality: Parkinson-volatility normalized trend persistence
    # Parkinson range accounts for intraday volatility, stabilizing the trend_consistency metric.
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 3. Overnight anomaly: Volatility-adjusted gap return
    # Captures the overnight information leg, scaled by recent Parkinson volatility to suppress noise.
    gap = ZSCORE((o - prev_c) / (prev_c + 1e-9) / (parkinson.rolling(20).mean() + 1e-3))

    # 4. Regime filter: Market-volatility normalized EMA crossover
    # Filters output during high-volatility market stress, reducing exposure to noise.
    mkt_ema = EMA(mkt_ret, 60)
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * mkt_ema / mkt_vol)

    # 5. Signal synthesis: Additive blending of microstructure, trend, and gap signals
    raw_signal = (0.4 * ZSCORE(amihud) + 0.3 * ZSCORE(trend_consistency) + 0.3 * gap)

    # 6. Smoothing: 150-day DECAYLINEAR to stabilize turnover
    # Longer horizon forces structural signal evolution and reduces transaction costs.
    smoothed_signal = DECAYLINEAR(raw_signal, 150) * regime_mask

    # Return cross-sectional rank for stable long-only book participation
    return RANK(smoothed_signal)