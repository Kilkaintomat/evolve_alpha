from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 60-day EMA
    # Captured via beta-neutralization to isolate idiosyncratic stock-specific skill
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Vwap Pressure: Mean-reverting signal capturing institutional drift
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 3. Macro Filter: USDRUB trend-conditional scaling
    # Adjust alpha based on macro-environment (FX trend)
    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
    macro_weight = np.sign(usd_delta)

    # 4. Robust Volatility Gate: Parkinson range volatility
    # Smoothed using DECAYLINEAR to improve stability and martin_recency
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = DECAYLINEAR(park, 60)

    # 5. Liquidity Component: Log-sigmoidal scaling of relative turnover
    # Log-scaling reduces outlier influence on the final ranking
    adv = TS_MEAN(vol, 60)
    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))

    # 6. Composite Construction
    # Weights balanced to emphasize trend, reversal, and macro conviction
    # Macro weight modulates the entire signal strength to account for regime risk
    raw_signal = (RANK(trend) * 0.5 - RANK(vwap_pressure) * 0.5) * RANK(rel_vol) * macro_weight
    
    # Normalized by smoothed range volatility to target stable risk-adjusted performance
    final_signal = raw_signal / (park_vol + 1e-9)

    # 7. Final Ranking
    # RANK ensures cross-sectional ordering is consistent and churn-resistant
    return RANK(final_signal)