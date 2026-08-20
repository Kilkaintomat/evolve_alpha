from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    
    # 1. Volatility Dampener: Parkinson range smoothed over 40 days
    # More adaptive window relative to parent for faster regime detection
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(40).mean())
    
    # 2. Overnight Gap with Liquidity-sensitive Decay
    # Use DECAYLINEAR instead of EMA to favor recent information
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = DECAYLINEAR(gap_conviction * vol_dampener, 120)
    
    # 3. Intraday Price Pressure (Mean Reversion)
    # Captures short-term drift relative to VWAP
    pressure = ((close / (vwap + 1e-9)) - 1.0) * vol_dampener
    
    # 4. Microstructure friction estimator with tighter stability constraints
    # Clipped to reduce outlier impact during liquidity droughts
    ratio = (LOG(high / low))**2
    spread = ratio.rolling(60).mean().clip(0, 0.5)
    
    # 5. Composite Alpha Generation with Dividend Interaction
    # Dividend yield acts as a long-term anchor to improve signal quality
    raw_signal = (0.4 * gap_signal) - (0.3 * RANK(pressure)) + (0.3 * RANK(spread))
    final_signal = raw_signal * (1.0 + 0.2 * RANK(div_yield))
    
    # Final cross-sectional ZSCORE ensures stability for B2 projection
    return ZSCORE(final_signal)