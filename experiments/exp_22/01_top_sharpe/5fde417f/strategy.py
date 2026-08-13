from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: USDRUB trend as a proxy for systemic risk
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Beta-Residual Trend: Longer 60d window to prioritize persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = ZSCORE(EMA(res_ret, 60))

    # 3. Microstructure Gap Factor: Normalized cross-sectionally to ensure stable distribution
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 4. Liquidity: Amihud liquidity shock, normalized
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = ZSCORE(amihud - TS_MEAN(amihud, 60))

    # 5. Volatility Regime Scaling: Applied selectively to the trend component
    # This prevents trend signals from dominating during high-volatility market crashes
    mkt_vol = TS_STD(mkt_ret, 20)
    vol_dampener = 1.0 / (1.0 + (mkt_vol / TS_MEAN(mkt_vol, 252)))

    # 6. Composite signal: Balanced blending of trend, microstructure, and liquidity
    # Higher weight on gap_anomaly helps capture mean-reversion during high-volatility
    raw_signal = (0.4 * trend_signal * vol_dampener) + (0.4 * gap_anomaly) - (0.2 * liq_shock)

    # 7. Adaptive Smoothing: 20-bar decay to balance signal responsiveness and turnover regularizer
    return RANK(DECAYLINEAR(raw_signal, 20))