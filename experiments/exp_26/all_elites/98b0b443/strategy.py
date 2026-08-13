from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap with Volume-Conviction
    # Use volume to weigh the significance of overnight price moves
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    
    # Extended EMA window to 90 to reduce rank churn and turnover cost
    gap_signal = EMA(gap_conviction, 90)
    
    # 2. Intraday Price Pressure (Mean Reversion Component)
    # Captures intraday overextension relative to VWAP
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Microstructure friction estimator (Corwin-Schultz)
    # Captures bid-ask spread proxies; dynamic clipping ensures stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = spread.clip(0, spread.rolling(252).mean())
    
    # 4. Composite Alpha with Volatility Scaling
    # Inversely scale by return volatility to prioritize lower-risk alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling
    
    # 5. Macro Regime Filter (USDRUB volatility)
    # Suppress signal when FX volatility is in the upper quartile to improve consistency
    fx_vol = TS_STD(usdrub.pct_change(), 20)
    regime_filter = 1.0 - RANK(fx_vol)
    
    # Final signal assembly
    factor = raw_signal * regime_filter
    
    # ZSCORE ensures the factor is stable across different market environments
    return ZSCORE(factor)