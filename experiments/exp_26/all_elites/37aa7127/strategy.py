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
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Overnight Gap with Log-Volume Conviction
    # Damped by LOG to prevent volume spikes from dominating the signal
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * LOG(volume / (vol_mean + 1e-6) + 1.0)
    # Extended window to 120 days to reduce signal churn and stabilize turnover
    gap_signal = EMA(gap_conviction, 120)
    
    # 2. Intraday Price Pressure (Mean Reversion)
    # Normalized by rank of volume to focus on the most liquid names
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator using 252-day EMA for stability
    ratio = (LOG(high / low))**2
    beta = EMA(ratio.rolling(2).max(), 252)
    gamma = EMA((LOG(high.rolling(2).max() / low.rolling(2).min()))**2, 252)
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = spread.clip(0, spread.rolling(60).quantile(0.95))
    
    # 4. Macro-Regime Filter: Directional USDRUB trend influence
    # Multiplicative scaling by sign ensures signal preserves directionality
    usr_delta = (usdrub / usdrub.shift(1)) - 1.0
    regime_filter = 1.0 + usr_delta.rolling(20).mean() * 5.0
    
    # 5. Volatility Scaling (60-day) to prioritize low-risk alpha
    # Using TS_STD as a volatility dampener
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    
    # 6. Composite Alpha
    # ZSCORE normalization enforces cross-sectional stationarity
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_filter
    
    return ZSCORE(raw_signal)