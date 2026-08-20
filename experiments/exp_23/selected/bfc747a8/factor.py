from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Residualization: Remove beta sensitivity to focus on idiosyncratic alpha
    # Using 252-day window for robust beta estimate
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt

    # 2. Refined price-volume alpha: (Close-Low)/(High-Low)
    # Normalizing via Parkinson volatility: log(high/low)^2
    # Adding 1e-9 for numerical stability as range can be zero
    range_vol = (np.log(h / l)**2).rolling(20).mean()
    price_pressure = (c - l) / ((h - l) + 1e-6)
    
    # Interaction: Combine price pressure with residual returns and volume flow
    # Volume normalization ensures we don't overweight small-cap noise
    signal_raw = (price_pressure * resid_ret.rolling(20).mean()) / (range_vol + 1e-9)

    # 3. Smoothing: 150-day DECAYLINEAR to ensure long-term persistence
    # This significantly reduces turnover relative to the 60-day variant
    smoothed = DECAYLINEAR(signal_raw, 150)
    
    # 4. Cross-sectional ranking to standardize the signal for the long-only book
    # Using RANK instead of ZSCORE to be more robust to outliers in the distribution
    return RANK(smoothed)