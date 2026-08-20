from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations; using adjusted close for momentum stability
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP deviation captures temporary price pressure/inefficiency
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Volume Flow: Normalizing vwap_spread by relative volume to weight conviction
    avg_vol = TS_MEAN(vol, 20)
    rel_vol = vol / (avg_vol + 1e-6)
    signal = vwap_spread * rel_vol
    
    # 3. Macro-Conditioning: Tilt based on 20-day USDRUB trend to capture regime flows
    fx_trend = (fx - fx.shift(20)) / (fx.shift(20) + 1e-8)
    signal = signal * fx_trend # Apply directional bias from FX movement

    # 4. Volatility Normalization: Use 10-day volatility to scale signal for current regime
    volatility = TS_STD(ret, 10)
    norm_signal = signal / (volatility + 1e-8)

    # 5. Beta-neutralization: Remove market beta component using 252-day window
    beta = REGBETA(norm_signal, mkt, 252)
    resid_signal = norm_signal - (beta.shift(1) * mkt)

    # 6. Smoothing: Apply 20-day decay to balance responsiveness and signal noise
    smoothed_signal = DECAYLINEAR(resid_signal, 20)

    # 7. Final Rank ensures cross-sectional consistency and robust tail behavior
    return RANK(smoothed_signal)