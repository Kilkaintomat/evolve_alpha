from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction with 10-bar smoothing
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility: Parkinson range stability with moderate smoothing
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    # Blending 20 and 60 EMA for trend stability over regimes
    trend = RANK(0.6 * EMA(res_ret, 20) + 0.4 * EMA(res_ret, 60)) * (1.0 + usd_trend)

    # 4. Lottery Effect and Trend Exhaustion: Suppress speculative bubbles and identify systemic exhaustion
    lottery = RANK(TS_MAX(ret, 10))
    # 60-bar distance-to-high penalizes names that are deeply below their recent range, capturing exhaustion
    dist_to_high = RANK(c / TS_MAX(c, 60))

    # 5. Vol-Volume Interaction: Style diversification with liquidity context
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal: Weighted combination of structural mechanisms
    # Balancing momentum persistence with risk/penalty metrics to stabilize the Martin ratio
    raw_signal = (0.35 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.25 * lottery - 0.2 * dist_to_high)
    final_signal = raw_signal * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Adaptive Ranking: Final rank produces the cross-sectional factor
    return RANK(final_signal)