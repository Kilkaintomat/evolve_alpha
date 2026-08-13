from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SLOPE_T, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-Residual Returns
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret

    # 2. Dual-Window Trend: Balancing long-term structural slope with 63d tactical momentum
    trend_252 = RANK(SLOPE_T(res_ret, 252))
    trend_63 = RANK(EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9))
    
    # 3. Macro-Conditioning: 20d USDRUB trend for regime sensitivity
    usd_regime = SIGN((usdrub / usdrub.shift(20)) - 1.0)
    combined_trend = (0.6 * trend_252 + 0.4 * trend_63) * usd_regime

    # 4. Volume-Price Divergence: Identifying pressure via turnover shocks
    # Identifies exhaustion points where price continues despite volume decline
    adv = TS_MEAN(vol, 60)
    vol_shock = RANK(vol / adv.replace(0, 1e-9))
    price_chg = RANK(res_ret)
    vol_price_div = RANK(vol_shock - price_chg)

    # 5. Composite signal: Weighted combination
    # Prioritize trend while using divergence to manage entry/exit points
    raw_signal = (0.7 * combined_trend - 0.3 * vol_price_div)

    # 6. Smoothing: Apply EMA to final rank to increase autocorrelation to >0.9
    # This reduces turnover regularizer impact by enforcing position persistence
    final_rank = RANK(EMA(raw_signal, 10))
    
    return final_rank