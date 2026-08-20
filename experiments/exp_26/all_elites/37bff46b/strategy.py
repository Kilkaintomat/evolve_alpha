from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, TS_MEAN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Volume-conviction weighted overnight gap signal
    # Log-volume scaling prevents outlier dominance while capturing liquidity-sensitive momentum
    vol_mean = TS_MEAN(volume, 60)
    vol_conviction = LOG(volume / (vol_mean + 1e-6) + 1)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    # Increased smoothing to 120d to reduce turnover costs significantly
    gap_signal = EMA(gap * vol_conviction, 120)
    
    # 2. Intraday Mean Reversion (VWAP Divergence)
    # Captures intraday overextension relative to institutional benchmarks
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Robust microstructure friction estimator (Corwin-Schultz)
    # Smoothed over 252 days to reduce noise and improve signal stability
    ratio = (LOG(high / low))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(high.rolling(2).max() / low.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1), 252)
    
    # 4. Composite Alpha with regime-aware risk scaling
    # Inversely scale by 60d return volatility to prioritize lower-risk alpha
    vol_scaling = 1.0 / (TS_STD(ret, 60) + 1e-9)
    raw_signal = (0.5 * gap_signal - 0.5 * pressure) * spread_signal * vol_scaling
    
    # 5. Final normalization for cross-sectional ranking
    # ZSCORE ensures the factor is stable across different market environments
    return ZSCORE(raw_signal)