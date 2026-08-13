from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime Indicator: 126d window provides persistence
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Residual Trend: Use 30d beta for adaptation; blend 20d/40d with slow tilt
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_slow = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    trend_signal = 0.2 * trend_fast + 0.8 * trend_slow

    # 3. Microstructure: VWAP-Price divergence normalized by volume
    # Captures intraday pressure where close deviates from volume-weighted support
    vwap_divergence = ZSCORE((c - vwap) / vwap)
    
    # 4. Liquidity: Amihud illiquidity shock component
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = ZSCORE((amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9))

    # 5. Volatility Regime Scaling: Dampen ONLY the trend component
    # Protect against trend-following failure during high-vol market stress
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite calculation: Combine components with specific structural dampening
    # Weights adjusted to integrate vwap_divergence as a microstructure reversal signal
    raw_signal = (trend_signal * macro_regime * regime_dampener) - (0.3 * vwap_divergence) - (0.2 * liq_shock)

    # 7. Final rank with increased 50d DECAYLINEAR smoothing to optimize turnover
    # Extended window drastically reduces churn to stabilize signal for T+1 execution
    return RANK(DECAYLINEAR(raw_signal, 50))