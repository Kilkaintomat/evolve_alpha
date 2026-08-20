from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-Close pressure
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Volume-weighted overnight gap
    # Captures liquidity-driven overnight information leakage
    gap = (o / c.shift(1)) - 1.0
    overnight_gap = RANK(gap) * RANK(val)

    # 3. Microstructure: Parkinson range (5-day window for regime sensitivity)
    # Captures intraday volatility shifts faster than the previous 20-day window
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = EMA(parkinson, 5)

    # 4. Momentum trend: 60-day cumulative return to capture persistence
    trend_signal = RANK(ret.rolling(60).sum())

    # 5. Lead-lag: Correlation with lagged market performance
    # Captures cross-sectional lead-lag anomalies distinct from momentum
    lead_lag = RANK(ret.rolling(10).corr(mkt_ret.shift(1)))

    # 6. Composite signal: additive combination of components
    # Scaling components directly without rigid macro-filters
    raw_signal = trend_signal + vwap_pressure + overnight_gap + lead_lag - 0.5 * RANK(vol_regime)

    # 7. Volatility scaling: using trailing 60-day returns to standardize risk
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final factor: 10-bar decay to balance turnover regularizer and signal decay
    # Optimized window to maintain RankIC while lowering autocorrelation
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 10)
    return final_factor