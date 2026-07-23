from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Isolate idiosyncratic return (beta-neutral) using 63 bars
    # Standard approach for capturing trend momentum
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Volume-price divergence mechanism
    # Measures the correlation between returns and turnover to capture microstructure anomalies
    vol_price_div = TS_CORR(ret, turnover, 63)

    # 3. Parkinson range (high-low) volatility normalization
    # Parkinson range is a robust estimate of daily volatility
    parkinson_vol = (np.log(high) - np.log(low))**2
    parkinson_vol_ema = EMA(parkinson_vol, 63)
    
    # 4. Combine idiosyncratic momentum with volume divergence
    # Normalized by Parkinson volatility to ensure rank stability across volatility regimes
    raw_factor = (resid_ret * vol_price_div) / (parkinson_vol_ema**0.5 + 1e-12)

    # 5. Smooth the signal using a 126-bar EMA to improve rank autocorrelation
    # Longer window stabilizes ranks and suppresses turnover observed in high-frequency signals
    smoothed_signal = EMA(raw_factor, 126)

    # 6. Impute NaNs with neutral 0 to preserve universe coverage without looking ahead
    # Using 0 maintains strict causality and avoids look-ahead biases
    smoothed_signal = smoothed_signal.fillna(0)

    # 7. Apply ZSCORE for cross-sectional ranking suitability
    # Standardizing makes the signal robust for top-K selection in the harness
    return ZSCORE(smoothed_signal)