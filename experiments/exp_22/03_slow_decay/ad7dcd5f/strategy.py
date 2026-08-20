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

    # 1. Macro-Regime Indicator: Combined FX and commodity trend dampener
    # Using 126-day trends to ensure signal stability and macro-regime persistence
    usd_trend = np.sign(usdrub.diff(126))
    oil_trend = np.sign(brent.diff(126))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Residual Momentum: Extended 252-bar window for persistence
    # Beta-neutralized returns using a slower window to avoid noisy daily flips
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * macro_regime

    # 3. Parkinson persistence: Volatility scaling to dampen signal in high-vol regimes
    # Parkinson range is more stable than close-to-close volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = RANK(EMA(park, 60) / (EMA(park, 252) + 1e-9))

    # 4. Liquidity-weighted Volume Trend to capture institutional flow pressure
    # Using volume relative to median turnover reduces noise and identifies accumulation
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 5. Composite construction: combine momentum with volume and vol-regime dampener
    # Weights balanced to emphasize persistent momentum and volume flow
    raw_signal = (0.7 * trend_signal + 0.3 * vol_trend) / (vol_dampener + 1.0)

    # 6. Final ranking: produce continuous cross-sectional signal
    # Rank ensures valid cross-sectional ordering; minimal smoothing here as the inputs are already smoothed
    return RANK(raw_signal)