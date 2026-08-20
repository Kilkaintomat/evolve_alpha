from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap with Log Volume Conviction (Rank normalized)
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    # Smooth with 60d EMA to capture trend while reducing churn
    gap_signal = RANK(EMA(gap_conviction, 60))
    
    # 2. Intraday Price Pressure (Mean Reversion Component, Rank normalized)
    pressure = RANK((close / (vwap + 1e-9)) - 1.0)
    
    # 3. Microstructure friction estimator (Corwin-Schultz, Rank normalized)
    # Smoothed with 252-day EMA for better structural stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    # Long horizon smoothing stabilizes the structural friction signal
    spread_signal = RANK(EMA(spread.clip(0, 1), 252))
    
    # 4. Composite Alpha Generation
    # Decouple signals: use independent components with equal weights for robustness
    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * spread_signal)
    
    # 5. Final normalization for cross-sectional ranking
    # ZSCORE ensures stable downstream beta-neutral book construction
    return ZSCORE(raw_signal)