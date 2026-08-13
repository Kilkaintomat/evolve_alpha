from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: USDRUB trend component
    # Signals regime shifts in rubles relative to previous 60 days
    usd_delta = (usdrub / usdrub.shift(60) - 1.0)

    # 2. Residual Trend: Longer 120-day beta-neutral momentum for stability
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 120)

    # 3. Microstructure: Mean-reverting vwap pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 4. Robust Volatility Gate: Parkinson range volatility replacement
    # Range-based vol (120d) captures intraday extremes more reliably for scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 120)

    # 5. Liquidity component: Relative turnover with log scaling to reduce outlier impact
    adv = TS_MEAN(vol, 60)
    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))

    # 6. Composite Construction: Combining momentum, reversal, macro-shift, and depth
    # Weights balanced to emphasize trend and macro stability over short-term pressure
    raw_signal = (RANK(trend) * 0.6 + RANK(usd_delta) * 0.2 - RANK(vwap_pressure) * 0.2) * RANK(rel_vol)
    
    # Final signal normalized by range volatility to scale risk-adjustments consistently
    final_signal = raw_signal / (park_vol + 1e-9)

    # 7. Smoothing and Ranking: DECAYLINEAR (40d) significantly reduces churn
    # This stabilizes the ranking and addresses the turnover penalty directly
    return RANK(DECAYLINEAR(final_signal, 40))