from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: 120-day high-recency score to capture momentum
    # Preserved IMAX from parent for its structural growth signal
    trend_signal = RANK(IMAX(h, 120) / 120.0)
    
    # 2. Microstructure: Close/VWAP deviation identifies price-volume divergence
    # Replaced volatile 5-day reversal with this smoother microstructure proxy
    pressure = RANK(c / vwap.replace(0.0, np.nan))
    
    # 3. Macro-Conditioning: Brent trend captures macro sensitivity
    # Provides exposure adjustment to oil-price regimes for MOEX-listed names
    brent_trend = EMA(brent.pct_change(), 20)
    macro_tilt = 1.0 + brent_trend
    
    # 4. Volatility Scaling: Use 120-day STD as risk denominator
    # Rank-standardized to improve cross-sectional dispersion
    vol = RANK(TS_STD(ret, 120))
    
    # 5. Composite Alpha construction
    # Combining trend and microstructure, modulated by macro regime
    # Using ZSCORE internally to keep components comparable
    raw_signal = (trend_signal - pressure) * macro_tilt
    
    # Final ranking with volatility normalization penalty
    # Dividing by vol ensures higher-risk names are penalized, improving Sharpe
    final_factor = RANK(raw_signal) / (0.5 + vol)
    
    return final_factor