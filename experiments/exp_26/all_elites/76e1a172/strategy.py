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

    # 1. Improved Overnight Gap with Log-Volume Conviction
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    # Logarithmic scaling reduces influence of volume outliers
    gap_conviction = gap * LOG(volume / (vol_mean + 1e-6) + 1.0)
    
    # Extended EMA window to 90 to reduce rank churn and turnover
    gap_signal = EMA(gap_conviction, 90)
    
    # 2. Intraday Price Pressure (Mean Reversion)
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator using 252-day EMA for stability
    ratio = (LOG(high / low))**2
    beta = EMA(ratio.rolling(2).max(), 252)
    gamma = EMA((LOG(high.rolling(2).max() / low.rolling(2).min()))**2, 252)
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = spread.clip(0, spread.rolling(60).quantile(0.95))
    
    # 4. Macro-Regime Filter: Gate signals based on USDRUB volatility trends
    usr_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_filter = 1.0 - RANK(usr_trend.abs().rolling(60).mean())
    
    # 5. Volatility Scaling (60-day) to prioritize low-risk alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    
    # 6. Composite Alpha
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_filter
    
    # Final cross-sectional output
    return ZSCORE(raw_signal)