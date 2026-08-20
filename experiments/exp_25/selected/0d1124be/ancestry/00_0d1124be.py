from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and macro-regime analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-trend filter: 60-day trend of USDRUB to condition signal
    # Normalizing trend captures directional macro regimes relevant to the MOEX
    macro_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0

    # 2. Amihud Illiquidity proxy: capturing microstructure friction
    amihud = (c / c_prev - 1.0).abs() / (val + 1e-6)

    # 3. Volume-weighted Gap: filtering institutional information flow
    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))

    # 4. Volatility-scaled Microstructure exhaustion: Close to VWAP divergence
    # Normalization by rolling volatility allows for adaptive sensitivity
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 5. Integrate signals: Combine components with macro-regime conditional weights
    # Multiply components by macro_trend to tilt against or with FX-induced volatility
    raw_signal = RANK(-RANK(amihud)) + RANK(gap) + (RANK(pressure) * macro_trend)

    # 6. Persistence Enforcement: 10-bar DECAYLINEAR to improve responsiveness
    # Reduced window lowers inertia and turnover regularizer impact
    smoothed_alpha = DECAYLINEAR(raw_signal, 10)

    # Final cross-sectional ranking defines the long-only strategy
    return RANK(smoothed_alpha)