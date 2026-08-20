from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract wide panels for optimized cross-sectional math
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Price Pressure: Relative deviation of close from VWAP
    # Captures microstructure friction, localized at the close
    pressure = (c - v) / (c + 1e-9)
    
    # 2. Reversal component: Short-term mean reversion of daily returns
    # Captured as negative return to favor mean reversion
    reversal = -ret
    
    # 3. ZSCORE normalization: Ensures pressure and reversal have balanced cross-sectional variance
    # This prevents arbitrary weighting from over-leveraging one component
    z_pressure = ZSCORE(pressure)
    z_reversal = ZSCORE(reversal)
    
    # 4. Parkinson Volatility: High/Low range proxy
    # Used to dampen signals when market noise is high
    parkinson = (hi / (lo + 1e-9)).rolling(20).mean()
    vol_dampener = 1.0 / (parkinson + 0.1)
    
    # 5. Liquidity conditioning: Condition by turnover to focus on stable names
    # Dampened by SQRT to avoid extreme concentration
    liq_weight = np.sqrt(TS_MEAN(t, 20) + 1e-9)
    
    # 6. Combined signal construction
    # Aggregated as a Z-weighted microstructure factor
    raw_signal = (z_pressure + z_reversal) * vol_dampener * liq_weight
    
    # 7. EMA smoothing: 20-day horizon to reduce high-frequency churn
    # This directly targets the turnover regularizer penalty by increasing signal persistence
    smoothed_signal = EMA(raw_signal, 20)
    
    # Return final ZSCORE for robust ranking performance
    return ZSCORE(smoothed_signal)