from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract components for price-volume-macro analysis
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price momentum: 60-day return to capture structural trends vs daily noise
    momentum = (c / SHIFT(c, 60)) - 1
    
    # 2. Liquidity filter: relative turnover to identify institutional flow presence
    avg_v = TS_MEAN(v, 60)
    rel_v = v / (avg_v + 1e-9)
    
    # 3. Macro tilt: USDRUB trend as a proxy for systemic risk regimes
    macro_trend = (usdrub / SHIFT(usdrub, 60)) - 1
    
    # Combine: Momentum weighted by liquidity, modulated by currency regime
    raw_alpha = momentum * rel_v * macro_trend
    
    # 4. Smoothing: EMA reduces signal churn/turnover (crucial for fitness)
    smoothed = EMA(raw_alpha, span=20)
    
    # 5. Normalization: ZSCORE ensures cross-sectional stability and robustness
    return ZSCORE(smoothed)