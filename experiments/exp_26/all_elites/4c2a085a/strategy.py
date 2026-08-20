from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM

def get_parkinson_vol(high, low, window=60):
    # Calculate Parkinson volatility to estimate intraday range-based risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap vs Intraday Pressure
    # Capture informational gaps relative to overnight volatility, independent of intraday liquidity
    gap = (open_px / close.shift(1)) - 1.0
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Idiosyncratic Risk Normalization
    # Use 60-day Parkinson volatility to dampen noisy, high-beta regimes
    p_vol = get_parkinson_vol(high, low, 60)
    
    # 3. Liquidity-Sensitive Scaling
    # Normalize by volume relative to 120-day mean to capture institutional conviction
    adv120 = TS_MEAN(vol, 120)
    vol_rel = vol / (adv120 + 1e-9)
    
    # 4. Composite Signal Assembly
    # Combine components with emphasis on idiosyncratic gap and pressure
    raw_signal = (gap * 0.6 + vwap_pressure * 0.4) * vol_rel / p_vol
    
    # 5. Non-linear Tail Amplification
    # Apply SIGNEDPOWER to amplify signal extremes in the tails
    amplified_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # 6. Smoothing and Ranking
    # EMA ensures responsiveness, while RANK provides stable cross-sectional distribution
    smoothed = EMA(amplified_signal, 30)
    return RANK(smoothed)