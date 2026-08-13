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

    # 1. Overnight Gap with Volume-Conviction
    # Use logarithmic volume scaling to reduce sensitivity to extreme volume spikes
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * np.log(1 + (volume / (vol_mean + 1e-6)))
    
    # Extended EMA window to 120 to reduce rank churn and turnover cost
    gap_signal = EMA(gap_conviction, 120)
    
    # 2. Intraday Price Pressure (Mean Reversion Component)
    # Captures intraday overextension relative to VWAP
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Smoothing spread estimator to reduce noise in signal
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = spread.rolling(252).mean()
    
    # 4. Macro-regime filter
    # Inversely gate exposure based on USDRUB volatility to avoid high-regime-uncertainty periods
    usd_vol = (usdrub / usdrub.shift(1) - 1).abs().rolling(60).std()
    regime_gate = 1.0 - RANK(usd_vol)
    
    # 5. Composite Alpha with Volatility Scaling
    # Scaled by 60-day volatility to prioritize consistent performance
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling * regime_gate
    
    # 6. Final normalization for cross-sectional ranking
    return ZSCORE(raw_signal)