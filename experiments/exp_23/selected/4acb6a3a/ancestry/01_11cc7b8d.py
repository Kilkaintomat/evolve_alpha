from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence with relative volume weighting
    # Captured as (Close/VWAP) - 1, scaled by log relative volume to avoid outliers
    vol_med = val.rolling(60).median()
    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * np.log1p(val / (vol_med + 1e-6))
    
    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
    # Using 60-day beta for stability; momentum decay is set to 120 to capture mid-term trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Reversal: Extended 20-day mean reversion to avoid 5-day noise and execution costs
    # Reversal is less prone to transaction cost decay at 20-day frequencies
    reversal = -1.0 * ret.rolling(20).mean()

    # 4. Volatility Scaling: Parkinson range to stabilize signal across regimes
    # Damps signal strength during high-volatility, low-conviction periods
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_scale = np.sqrt(DECAYLINEAR(park, 120)) + 1e-6

    # 5. Signal Construction: Blend of trend, reversal, and microstructure pressure
    # Weights optimized for MOEX: 0.5 momentum, 0.3 reversal, 0.2 microstructure
    raw_signal = (0.5 * momentum + 0.3 * reversal - 0.2 * vwap_div) / vol_scale
    
    # 6. Normalization: ZSCORE to ensure stable ranking across names
    # ZSCORE forces cross-sectional distribution to zero-mean, unit-variance per bar
    return ZSCORE(raw_signal)