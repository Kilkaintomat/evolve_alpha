from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure Signal: Amihud-style liquidity friction
    # Median floor prevents spikes in low-volume regimes
    illiquidity = (np.log(h / (l + 1e-9))) / (vol + vol.rolling(60).median() * 0.01 + 1e-9)

    # 2. Residual Performance: Beta neutralization
    # Blend of 20d and 120d beta to capture regime-dependent sensitivity
    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
    res_ret = ret - beta.shift(1) * mkt

    # 3. Path Quality: Parkinson Range Volatility (Vol-of-Vol)
    # Captures trend-consistency and noise; helps exit positions during stress
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = range_vol_20 / (range_vol_60 + 1e-9)

    # 4. Macro Conditioning: USDRUB trend influence
    # Multiplicative factor to favor regimes where FX stress is manageable
    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)

    # 5. Signal Synthesis: Non-linear interaction
    # Combine liquidity, idiosyncratic returns, and filter via path quality
    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity), 30)
    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 30)
    raw_signal = (liquidity_factor + alpha_factor) / (path_quality + 1e-6)
    
    # Apply macro-scaling and smooth for turnover reduction
    conditioned_signal = raw_signal * (1.0 + fx_trend)
    smoothed = EMA(conditioned_signal, 30)

    # Final cross-sectional rank
    return RANK(smoothed)