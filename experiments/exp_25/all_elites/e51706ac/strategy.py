from __future__ import annotations
import pandas as pd
from helper import EMA, LOG, SHIFT, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract liquidity and macro data
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate liquidity shock: LOG turnover vs its 60-day trend
    # Using 60-day window to reduce information decay and noise
    avg_turnover = EMA(turnover, 60)
    liq_shock = LOG(turnover / avg_turnover)
    
    # Integrate macro conditioning: sign of USDRUB move impacts liquidity preference
    # We use a 20-day trend of USDRUB to identify regime
    macro_trend = usdrub / SHIFT(usdrub, 20)
    
    # Combine into a composite factor: liquidity shock adjusted by macro environment
    # This interaction helps capture regime-specific liquidity anomalies
    raw_factor = liq_shock * macro_trend
    
    # Apply EMA to output to reduce signal turnover and stabilize the ranking
    # This addresses the high turnover penalty observed in parent programs
    smoothed_factor = EMA(raw_factor, 10)
    
    # Cross-sectional ZSCORE to ensure relative performance ranking
    return ZSCORE(smoothed_factor)