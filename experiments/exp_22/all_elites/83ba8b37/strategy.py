from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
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

    # 1. Macro-Regime Indicator: Combined FX and commodity trend
    # We use a 126-bar window to capture structural trends rather than daily noise
    usd_trend = np.sign(usdrub.diff(126))
    oil_trend = np.sign(brent.diff(126))
    macro_regime = usd_trend * oil_trend

    # 2. Beta-neutral trend with extended persistence (252 bars)
    # Longer window reduces churn and captures longer-term momentum cycles
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)) * macro_regime

    # 3. Parkinson vol-persistence for stable scaling
    # 126-bar window ensures the dampener itself does not create high-frequency noise
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_persistence = RANK(EMA(park, 20) / (EMA(park, 126) + 1e-9))

    # 4. Liquidity-weighted gap
    # Using 126-day smoothing to avoid fast microstructure noise
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 126)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 5. Composite construction: Multiplicative dampener for stability
    # We use (1.0 + vol_persistence) to safely scale the signal in regime shifts
    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) / (1.0 + vol_persistence)

    # 6. Final rank producing continuous cross-sectional signal
    return RANK(raw_signal)