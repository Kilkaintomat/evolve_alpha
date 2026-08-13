from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Indicator: Smoothed FX and Commodity trends using tanh
    # tanh replaces np.sign to allow granular regime transitions and suppress binary signal noise
    usd_trend = np.tanh(usdrub.pct_change(126))
    oil_trend = np.tanh(brent.pct_change(126))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Residual Momentum: Extended 252-bar window for persistence
    # Beta-neutralized returns with 252-bar window to reduce noise and improve rank autocorrelation
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Path-quality filter: weigh trend strength by its risk-adjusted consistency to prune noise
    trend_strength = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
    trend_signal = RANK(trend_strength) * macro_regime

    # 3. Parkinson persistence: Volatility scaling to dampen signal in high-vol regimes
    # Using 252-day baseline matches the trend window for consistent regime normalization
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(park, 60) / (EMA(park, 252) + 1e-9)

    # 4. Liquidity-weighted Volume Trend to capture institutional flow pressure
    # Increased window to 252d to capture persistent volume accumulation
    vol_trend = RANK(vol / TS_MEAN(vol, 252).replace(0, 1e-9))

    # 5. Composite construction: combine momentum with volume and vol-regime dampener
    # Weights balanced to emphasize persistent momentum and volume flow while dampening via vol_dampener
    raw_signal = (0.7 * trend_signal + 0.3 * vol_trend) / (1.0 + vol_dampener)

    # 6. Final ranking: produce continuous cross-sectional signal
    # Rank ensures uniform distribution and neutralizes outliers across the cross-section
    return RANK(raw_signal)