from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased lookback window to 252d to promote rank stability
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 252))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 3. Residual Trend: Beta-neutral momentum using 252-day window
    # Longer lookback promotes rank stability and reduces turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))

    # 4. Institutional flow pressure: Continuous VWAP deviation measure
    # Replaces the brittle binary filter for more robust signal flow
    vwap_pressure = RANK(c / vwap.replace(0, np.nan) - 1.0)

    # 5. Liquidity-risk premium: Cross-sectional liquidity-beta
    # Interaction between turnover ratio and residual momentum
    turnover_ratio = (vol / TS_MEAN(vol, 60).replace(0, 1e-9))
    liq_risk = RANK(turnover_ratio * trend)

    # 6. Composite Signal construction
    # Adaptive scaling using vol_term integrated into divergence signals
    raw_signal = (0.4 * trend - 0.2 * cs_spread - 0.2 * vwap_pressure + 0.2 * liq_risk)
    final_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 7. Final cross-sectional ranking
    # Ensures uniform signal distribution across the universe
    return RANK(final_signal)