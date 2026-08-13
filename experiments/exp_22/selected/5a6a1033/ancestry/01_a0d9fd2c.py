from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residual Trend: Beta-neutral momentum using 60-day window
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 60)

    # 2. Price-Volume Interaction: Mean-reverting vwap pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # 3. Robust Volatility Gate: Parkinson range volatility replacement
    # Parkinson estimates range-based vol, more stable than simple TS_STD
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 60)

    # 4. Liquidity Component: Log-sigmoidal scaling of relative turnover
    # Log-scaling reduces outlier influence compared to raw turnover ratios
    adv = TS_MEAN(vol, 60)
    rel_vol = np.log1p(vol / adv.replace(0, 1e-9))

    # 5. Composite Construction
    # Balancing momentum (trend), reversal (pressure), and volume-based conviction
    raw_signal = (RANK(trend) * 0.5 + RANK(vwap_pressure) * -0.5) * RANK(rel_vol)
    
    # Final signal normalized by robust range volatility to address martin_recency
    final_signal = raw_signal / (park_vol + 1e-9)

    # 6. Final Ranking
    # RANK ensures cross-sectional ordering is consistent and stable per bar
    return RANK(final_signal)