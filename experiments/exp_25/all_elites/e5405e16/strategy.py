from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure Pressure: close to vwap deviation
    # Captured as a mean-reversion signal, normalized to handle scale differences
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    vwap_norm = ZSCORE(vwap_pressure)
    
    # 2. Structural Illiquidity Metric: Amihud-style proxy
    # Measures cost-per-unit-turnover to identify risk-premium stocks
    illiquid = np.abs(ret) / (val + 1e-6)
    illiquidity_score = ZSCORE(EMA(illiquid, 20))
    
    # 3. Composite Alpha Construction
    # Integrate mean-reversion and liquidity risk with balanced weighting
    # Using ZSCORE ensures the signal is cross-sectionally stable
    raw_alpha = vwap_norm + (0.5 * illiquidity_score)
    
    # 4. Signal Responsiveness Tuning
    # Using a 20-day EMA to replace the 120-day window, reducing churn
    # and improving information decay horizons against beta-residual returns
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # 5. Final RANK cross-sectional transformation
    # Returns a rank-ordered signal suited for long-only book formation
    return RANK(smoothed_alpha)