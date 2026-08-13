from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized cross-sectional computation
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-conditioned Overnight Gap
    # Use USDRUB rate-of-change as a filter to adjust gap significance based on external macro shocks
    usdrub_roc = (usdrub / usdrub.shift(5) - 1.0)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    # Scale gap by macro trend and volume conviction to isolate structural information
    gap_conviction = gap * (1.0 + usdrub_roc) * (np.log(volume / TS_MEAN(volume, 60) + 1))
    gap_signal = RANK(EMA(gap_conviction, 30))
    
    # 2. Short-term Intraday Price Pressure
    # Focus on the deviation from VWAP as a mean-reverting signal
    pressure = RANK((close / (vwap + 1e-9)) - 1.0)
    
    # 3. Liquidity-adjusted Corwin-Schultz Spread
    # Use a faster 60-day window to capture current microstructure frictions
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(60).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    spread_signal = RANK(EMA(spread.clip(0, 1), 60))
    
    # 4. Composite Alpha Generation
    # Use weights that prioritize gap discovery and price pressure over slower friction metrics
    raw_signal = (0.5 * gap_signal) - (0.3 * pressure) + (0.2 * spread_signal)
    
    # Final cross-sectional normalization for stable beta-neutral projection
    return ZSCORE(raw_signal)