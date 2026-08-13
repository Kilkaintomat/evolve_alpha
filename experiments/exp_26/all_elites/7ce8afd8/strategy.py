from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract liquidity and pricing features
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate relative price pressure: close vs vwap
    # This captures short-term microstructure imbalance (pressure to return to vwap)
    price_pressure = (close - vwap) / vwap
    
    # Smooth with decay_linear to prioritize recent data while reducing noise-induced turnover
    smoothed_pressure = DECAYLINEAR(price_pressure, 20)
    
    # Calculate macro regime: 20-day trend of USDRUB
    # This helps condition the factor on FX volatility regimes often impacting MOEX liquidity
    fx_trend = usdrub / SHIFT(usdrub, 20) - 1.0
    
    # Compute final alpha: interaction of price pressure and macro regime
    # Use zscore to normalize across the cross-section
    alpha = ZSCORE(smoothed_pressure * fx_trend)
    
    return alpha