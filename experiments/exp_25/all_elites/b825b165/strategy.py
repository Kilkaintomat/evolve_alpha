from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, DECAYLINEAR, SHIFT, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: VWAP reversal
    # Deviation of close price from VWAP captures mean reversion pressure
    vwap_dev = (vwap - c) / (c + 1e-9)
    
    # 2. Volatility Scaling
    # Normalize by trailing 60-day volatility to prioritize quality moves
    vol_scale = TS_STD(r, 60)
    scaled_alpha = vwap_dev / (vol_scale + 1e-9)
    
    # 3. Macro-Conditioned Tilt
    # Multiply by the sign of the 20-day USDRUB trend to adapt to FX regimes
    usd_trend = (usd / SHIFT(usd, 20)) - 1.0
    macro_tilt = np.sign(usd_trend)
    signal = scaled_alpha * macro_tilt
    
    # 4. Non-linear scaling for signal dispersion
    # Dampen extreme cross-sectional outliers for stability
    dampened = SIGNEDPOWER(signal, 0.5)
    
    # 5. Smoothing for turnover reduction
    # DECAYLINEAR preserves recent alpha while reducing churn
    smoothed = DECAYLINEAR(dampened, 20)
    
    # 6. Final cross-sectional ranking
    return ZSCORE(smoothed)