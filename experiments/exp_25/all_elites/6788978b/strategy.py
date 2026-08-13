from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure pressure: daily price deviation from VWAP
    # This captures short-term liquidity exhaustion (mean reversion)
    pressure = (close / vwap) - 1.0
    
    # 2. Macro-conditioning: 60-day USDRUB trend as a regime filter
    # Scales the liquidity signal based on FX-implied market stress
    macro_trend = usdrub - SHIFT(usdrub, 60)
    
    # 3. Composite signal: multiply pressure by macro regime
    # Regime-adjusted alpha prevents the factor from blindly trading in all market conditions
    raw_signal = pressure * macro_trend
    
    # 4. Smoothing via DECAYLINEAR to reduce churn and improve stability
    # 60-bar window targets significant reduction in annual turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 5. Final RANK cross-sectional transformation for a stable alpha factor
    # Normalization ensures the factor remains within a predictable bounds for book ranking
    return RANK(smoothed_signal)