from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_CORR, SCALE
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and liquidity data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Momentum component: Smoothed slope of close over 30 bars
    # Use EMA to reduce turnover and increase persistence compared to raw SLOPE_T
    momentum = EMA(SLOPE_T(c, 30) / c, 10)
    
    # 2. VWAP pressure component: Relative deviation from VWAP
    # Represents intraday liquidity pressure, capturing structural anomalies
    vwap_pressure = (c / vwap) - 1.0
    
    # 3. Macro regime conditioning: Sensitivity to FX trends
    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
    macro_tilt = TS_CORR(c, usdrub, 60)
    
    # 4. Combine and Z-score for robust cross-sectional ordering
    # Weightings reflect a balance between momentum, liquidity, and macro sensitivity
    combined = 0.5 * ZSCORE(momentum) + 0.3 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt)
    
    # Return the ranked wide factor
    return combined