from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format using secid as columns
    close = panel['close'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate 20-day price momentum (trend component)
    # Momentum captures the persistence of price direction
    momentum = close / close.shift(20) - 1
    
    # Calculate 60-day average daily turnover for liquidity weighting
    # Institutions leave footprints in volume; normalize by long-term average
    avg_val = TS_MEAN(value, 60)
    liq_adj = value / (avg_val + 1e-9)
    
    # Calculate 60-day USDRUB trend as a macro-regime tilt
    # Currency volatility often indicates systemic risk shifts in the Russian market
    macro_tilt = (usdrub / usdrub.shift(60) - 1).mean(axis=1)
    
    # Combine momentum and liquidity as the core alpha signal
    # High volume during a trend suggests institutional participation
    raw_signal = momentum * liq_adj
    
    # Multiply by macro-tilt to adjust for regime sensitivity
    # This shifts the signal focus towards exogenous macro factors
    factor_with_macro = raw_signal.multiply(macro_tilt, axis=0)
    
    # Apply EMA for turnover reduction and signal smoothing
    # Reduces high-frequency churn and improves the rank autocorrelation
    smoothed = EMA(factor_with_macro, span=20)
    
    # Apply ZSCORE to normalize cross-sectionally
    # Ensures the signal is robust and comparable across the universe
    return ZSCORE(smoothed)