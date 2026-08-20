from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap with Log Volume Conviction
    # Use logarithmic scaling for volume to reduce outlier impact on signal
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    # Smoothed significantly to reduce turnover (60 bar EMA)
    gap_signal = EMA(gap_conviction, 60)
    
    # 2. Intraday Price Pressure (Mean Reversion Component)
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Smoothed with 252-day EMA for better structural stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1), 252)
    
    # 4. Macro-Regime Filter: Deactivate signal when USDRUB trend is extreme
    usr_trend = (usdrub / usdrub.shift(60)) - 1
    regime_filter = 1.0 - RANK(usr_trend.rolling(60).std())
    
    # 5. Composite Alpha with Long-term Volatility Scaling
    # Use 60-day volatility to prioritize structural lower-risk alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_filter
    
    # 6. Final normalization for cross-sectional ranking
    return ZSCORE(raw_signal)