from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, TS_STD, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives as daily returns to ensure stationarity
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')

    # 1. Beta-Residual Alpha: Isolate stock-specific return components
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Microstructure: Normalized momentum on residual returns
    # Capturing residual-return persistence instead of raw price momentum
    mom_res = RANK(DECAYLINEAR(res_ret, 60))

    # 3. Volatility-Normalized Trend consistency (Parkinson)
    # Using residual returns for consistency in trend quality estimation
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Abnormal liquidity flow
    # Identifies institutional participation shifts through abnormal turnover
    abnormal_turnover = RANK(turnover / (TS_MEAN(turnover, 20) + 1e-9))

    # 5. Synthesis: Beta-adjusted composite
    # Balancing residual momentum, trend, and liquidity flow
    raw_signal = 0.4 * mom_res + 0.3 * trend_consistency + 0.3 * abnormal_turnover
    
    # 6. Adaptive Regime Filter: Market volatility scaling
    # Dampens signal in high-stress (high-vol) environments to preserve capital
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(1.5 * mkt_ret.ewm(span=120, adjust=False).mean() / mkt_vol)
    
    # Return the final ranked alpha signal for long-only book participation
    return RANK(raw_signal * regime_mask)