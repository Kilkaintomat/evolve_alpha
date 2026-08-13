from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, SHIFT, RANK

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

    # 1. Macro Regime Gate: Filter signal by FX volatility to avoid regime-break instability
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_filter = 1.0 / (1.0 + fx_trend.abs().rolling(60).mean())

    # 2. Overnight Gap with Log Volume Conviction
    # Using log scaling reduces the impact of extreme volume outliers on the signal
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * np.log1p(volume / (vol_mean + 1e-6))
    
    # Increased smoothing window to 90 to improve signal persistence and reduce turnover cost
    gap_signal = EMA(gap_conviction, 90)
    
    # 3. Intraday Price Pressure (Mean Reversion Component)
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Microstructure friction estimator (Corwin-Schultz)
    # Use extended EMA for spread stabilization
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, spread.rolling(252).quantile(0.95)), 60)
    
    # 5. Composite Alpha with Long-Term Volatility Scaling
    # Use 60-day volatility to prevent transient spikes from dominating the alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_filter
    
    # Return ZSCORE/RANK ensures the factor is stable across different market environments
    return ZSCORE(raw_signal)