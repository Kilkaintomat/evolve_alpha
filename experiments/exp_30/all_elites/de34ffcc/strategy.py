from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data for calculations
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate a smoothed volume trend using EMA to dampen noise and reduce turnover
    # Window 20 approximates a trading month for persistence
    v_trend = EMA(v, 20) - EMA(v, 60)
    
    # Liquidity pressure: VWAP-to-Close deviation captures intraday execution impact
    # Normalizing with ZSCORE to make it cross-sectionally stable and comparable
    liq_pressure = ZSCORE(c / vwap - 1.0)
    
    # Combine the volume trend (momentum component) with the liquidity pressure (reversal component)
    # ZSCORE transforms both to a standard normal distribution across the cross-section
    # Result is a continuous, rankable factor which is more nuanced than binary thresholds
    combined_factor = ZSCORE(v_trend) + liq_pressure
    
    # Apply a final EMA to the factor to ensure persistence and lower churn further
    # Final output is ZSCORE-normalized for stability in the ranking harness
    return ZSCORE(EMA(combined_factor, 5))