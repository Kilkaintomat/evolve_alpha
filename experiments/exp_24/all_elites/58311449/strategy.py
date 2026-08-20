from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-pressure with extreme-deviation amplification
    # Captured as (c-vwap)/c; amplified by sign to emphasize momentum persistence
    vwap_raw = (c - vwap) / (c + 1e-9)
    vwap_pressure = vwap_raw.abs() ** 0.5 * np.sign(vwap_raw)

    # 2. Residual Performance: 30-day dynamic beta neutralization
    # Tighter window (30d) tracks rapid shifts in systemic correlation
    beta = REGBETA(ret, mkt, 30)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Path Quality: Volatility of Volatility (Vol-of-Vol) penalty
    # Penalizes unstable price paths to improve Martin ratio consistency
    range_vol = (np.log(h / (l + 1e-9))**2)
    vol_of_vol = range_vol.rolling(20).std() + 1e-9
    stability_scaler = 1.0 / (1.0 + 0.5 * RANK(vol_of_vol))

    # 4. Macro: FX-volatility interaction
    # Multiplicative scaling ensures alpha reflects macro risk
    fx_trend = (EMA(fx, 20) - EMA(fx, 10))
    fx_vol = fx.rolling(20).std() + 1e-9
    fx_conviction = (fx_trend / fx_vol).clip(-2, 2)

    # 5. Synthesis: Alpha calculation
    # Combine residuals and microstructure with responsiveness
    base_alpha = res_ret + 0.5 * vwap_pressure
    conditioned_alpha = base_alpha * stability_scaler * (1.0 + 0.5 * fx_conviction)
    
    # Final smoothing: 15-day window to reduce autocorrelation and boost responsiveness
    smoothed = EMA(conditioned_alpha, 15)

    # Return cross-sectional rank
    return RANK(smoothed)