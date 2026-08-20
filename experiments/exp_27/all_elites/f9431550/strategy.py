from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives for divergence computation
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual Macro Data
    ret = panel['ret'].unstack('secid')
    
    # Divergence: Price/VWAP relative to mean, identifying microstructure imbalances
    # 1e-12 prevents division by zero in liquid conditions
    divergence = (c / (v + 1e-12)) - 1.0
    
    # Macro-Conditioning: Use USDRUB trend to sign the divergence signal
    # This forces the divergence signal to align with macro-regime shifts
    usd_trend = usdrub.rolling(20).mean() / usdrub.shift(20) - 1.0
    macro_signal = divergence * np.sign(usd_trend)
    
    # Risk Management: Vol-adjustment using 20-day rolling return volatility
    # Normalizes signal strength by the recent dispersion of each security
    vol_adj = 1.0 / (ret.rolling(20).std() + 1e-6)
    
    # Composite Alpha: Combining divergence with macro-sign and vol-normalization
    raw_alpha = macro_signal * vol_adj
    
    # Turnover Optimization: Increase EMA window to 40 to reduce signal churn
    # This balances responsiveness to microstructure with turnover constraints
    smoothed_alpha = EMA(raw_alpha, 40)
    
    return smoothed_alpha