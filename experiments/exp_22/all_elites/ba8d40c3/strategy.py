from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Endogenous Microstructure: VWAP-to-Price ratio captures price pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0
    pressure_signal = RANK(EMA(vwap_pressure, 10))

    # 2. Adaptive Multi-scale Residual Trend: Decay-weighted beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Use trend persistence with DECAYLINEAR for better signal memory
    trend_signal = RANK(DECAYLINEAR(res_ret, 40))

    # 3. Microstructure Gap Factor: Normalized cross-sectionally to stabilize influence
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE(overnight - intraday)

    # 4. Liquidity: Rank-based Amihud shock to reduce sensitivity to outliers
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK(amihud - TS_MEAN(amihud, 126))

    # 5. Volatility Regime Scaling: Market vol dampener for risk-adjusted ranking
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite signal: Balanced blending of trend, microstructure, and liquidity
    raw_signal = (0.4 * trend_signal + 0.3 * gap_anomaly + 0.3 * pressure_signal - 0.2 * liq_shock) * regime_dampener

    # 7. Final rank with 20-bar DECAYLINEAR smoothing to balance responsiveness and turnover
    return RANK(DECAYLINEAR(raw_signal, 20))