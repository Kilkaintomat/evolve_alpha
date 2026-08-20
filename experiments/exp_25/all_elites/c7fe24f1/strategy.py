from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, SHIFT, ZSCORE, TS_STD, TS_MEAN, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Range: Volatility conditioning to identify intraday risk regimes
    # Scaling factor for normalizing price divergence to intraday volatility
    parkinson_range = ((np.log(h) - np.log(l))**2.0) / (4.0 * np.log(2.0))
    vol_scale = TS_MEAN(parkinson_range, 20)**0.5

    # 2. Intraday Pressure: Standardized price divergence scaled by range volatility
    # Normalization prevents high-conviction but high-volatility noise from dominating
    raw_pressure = (c - vwap) / (c + 1e-9)
    intraday_pressure = SIGNEDPOWER(ZSCORE(raw_pressure / (vol_scale + 1e-9)), 1.2)

    # 3. Overnight Gap: Captures liquidity shifts from close to open
    # ZSCORE aligns the component with the pressure signal for composite alpha
    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
    
    # 4. Conditioning: Correlation between returns and volume as a proxy for conviction
    # Use a 20-day window to maintain responsiveness to local microstructure shifts
    ret_vol_corr = TS_CORR(ret, v, 20)

    # 5. Integrated Signal Construction
    # Combine pressure and gap with conviction, avoiding excessive churn
    raw_signal = (intraday_pressure + gap) * ret_vol_corr

    # 6. Persistence Enforcement: 45-day EMA balancing turnover and signal lag
    # The window selection reduces lag compared to 90-day approaches, lowering turnover penalty
    smoothed_alpha = EMA(raw_signal, 45)

    # 7. Final cross-sectional ranking
    # Provides the robust ordinal signal required for the long-only book
    return RANK(smoothed_alpha)