from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base primitives
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    # Measures transient liquidity shocks using high/low price ratios
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(20).mean()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))
    spread_signal = EMA(spread.clip(0, 1), 60) # Smoothed to reduce signal turnover

    # 2. Intraday Pressure: VWAP divergence
    # Captures intraday mean reversion/pressure relative to volume-weighted benchmarks
    pressure = (c / (vw + 1e-9)) - 1.0
    
    # 3. Macro-Regime Filter: USDRUB trend influence
    # Deactivates signal responsiveness during extreme FX-driven volatility
    usr_trend = (usdrub / usdrub.shift(60)) - 1
    regime_filter = 1.0 - RANK(usr_trend.rolling(60).std())
    
    # 4. Composite Alpha Generation
    # Microstructure spread (friction) * Pressure (reversion) * Macro-filter
    # Using rank-based synthesis to maintain cross-sectional robustness
    raw_signal = (RANK(spread_signal) - RANK(pressure)) * regime_filter
    
    # 5. Final Normalization: ZSCORE for stable projection
    # Standardizes the signal cross-sectionally to enable consistent exposure across the book
    return ZSCORE(raw_signal)