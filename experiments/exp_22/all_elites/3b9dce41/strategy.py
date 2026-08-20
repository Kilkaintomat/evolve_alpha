from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Macro-Regime Indicator: Combined FX and Oil 60-day trends to capture commodity-linked sensitivity
    # Using sign-based flipping to adjust to macro-regime direction
    usd_trend = np.sign(usdrub.diff(60))
    oil_trend = np.sign(brent.diff(60))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Beta-neutralized trend component with 120-bar window for persistence
    # Using longer windows reduces high-frequency turnover and improves stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 3. Liquidity-weighted gap with DECAYLINEAR smoothing for recency-sensitive performance
    # DECAYLINEAR is superior to simple EMA for capturing decaying alpha signals
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Parkinson volatility persistence to damp signals in high-regime regimes
    # Standardizing by rank-normalized volatility avoids extreme factor outliers
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_persistence = RANK(EMA(park, 20) / (EMA(park, 120) + 1e-9))

    # 5. Composite construction: Adaptive rank-based blending modulated by macro-conditions
    # Normalizing weights through RANK+RANK ensures both mechanisms contribute balanced information
    raw_signal = (RANK(trend_signal) + RANK(gap_signal)) * macro_regime / (vol_persistence + 1.0)

    # 6. Final ranking: produce continuous cross-sectional signal
    return RANK(raw_signal)