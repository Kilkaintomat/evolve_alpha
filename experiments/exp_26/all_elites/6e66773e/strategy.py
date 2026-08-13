from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure and liquidity analysis
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Alpha: Volume-weighted drift
    # Captured as price drift (c/o) modulated by relative volume to identify conviction shifts
    intra_drift = (c / o) - 1.0
    # EMA-based VWAP component to capture liquidity-weighted momentum
    conviction = EMA(ret * v, 20) / (EMA(v, 20) + 1e-9)
    micro_signal = intra_drift * conviction

    # 2. Alpha Synthesis & Smoothing
    # Combine microstructure components and apply DECAYLINEAR for recency-weighted stability
    raw_alpha = micro_signal
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # 3. Beta-Neutralization
    # Standardizing risk exposure using rolling 60d OLS beta to ensure idiosyncratic alpha
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)

    # 4. Volatility Scaling with EMA Smoothing
    # Use EMA-smoothed Parkinson range to dampen volatility denominator noise
    parkinson_raw = (np.log(h) - np.log(l))**2
    parkinson_vol = EMA(parkinson_raw, 60).pow(0.5)
    final_signal = neutral_alpha / (parkinson_vol + 1e-9)

    # Final cross-sectional normalization for cross-sectional stationarity
    return ZSCORE(final_signal)