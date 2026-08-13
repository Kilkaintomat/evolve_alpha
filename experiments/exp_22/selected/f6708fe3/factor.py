from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility: Parkinson range stability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Macro-Conditioned Residual Trend: Beta-neutral momentum scaled by USDRUB trend
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    usd_trend = (usdrub / usdrub.shift(20) - 1.0)
    trend = RANK(EMA(res_ret, 20) * (1.0 + usd_trend))

    # 4. Lottery Effect and Drawdown Penalty: Suppress speculative bubbles and weak performers
    lottery = RANK(TS_MAX(ret, 5))
    drawdown_penalty = RANK(TS_MIN(ret, 10)) # Penalize recent extreme negative shocks

    # 5. Vol-Volume Interaction: Style diversification
    vol_int = RANK(TS_STD(ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite Signal: Weighted combination of structural mechanisms
    # Increased focus on drawdown_penalty to address negative Martin ratio
    raw_signal = (0.3 * trend + 0.2 * vol_int - 0.2 * cs_spread - 0.3 * lottery - 0.2 * drawdown_penalty) * (1.0 / (vol_term.pow(0.5) + 1e-9))

    # 7. Refinement: Apply Z-score normalization for tail stability
    normed = ZSCORE(raw_signal)

    # 8. Adaptive Smoothing: Use shorter decay for responsiveness to improve Martin ratio
    # Using DECAYLINEAR(5) to prioritize recent regimes
    return RANK(DECAYLINEAR(normed, 5))