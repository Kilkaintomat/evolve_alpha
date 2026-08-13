from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Entrypoint for alpha factor generation.
    Uses overnight/intraday decomposition and liquidity-conditioned microstructure friction.
    """
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Volatility Dampener: Parkinson range to adjust for regime-specific noise
    # Parkinson vol provides a robust measure of intraday volatility
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(20).mean())
    
    # 2. Overnight Gap with Log Volume Conviction
    # Scales the gap by relative volume to filter noise
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (np.log(volume / (vol_mean + 1e-6) + 1))
    # Apply vol_dampener to reduce turnover in volatile regimes
    gap_signal = RANK(EMA(gap_conviction * vol_dampener, 60))
    
    # 3. Intraday Price Pressure (Mean Reversion)
    # Captures short-term drift relative to VWAP
    pressure = RANK(((close / (vwap + 1e-9)) - 1.0) * vol_dampener)
    
    # 4. Microstructure friction estimator (Corwin-Schultz)
    # Reduced window to 60 days for faster responsiveness to liquidity shifts
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(60).mean() # Faster window
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    spread_signal = RANK(spread.clip(0, 1))
    
    # 5. Composite Alpha Generation
    # Equal weighting of components for robustness without overfitting
    raw_signal = (0.4 * gap_signal) - (0.3 * pressure) + (0.3 * spread_signal)
    
    # 6. Final normalization for cross-sectional ranking
    # ZSCORE ensures stable downstream beta-neutral book construction
    return ZSCORE(raw_signal)