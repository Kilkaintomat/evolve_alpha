from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP deviation (price pressure)
    # Captures mean-reversion potential relative to daily volume-weighted average price
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Liquidity conditioning: Stable turnover-based liquidity metric
    # Use 60-day mean of turnover to identify consistently liquid assets for stability
    liquidity_filter = TS_MEAN(volume, 60)
    
    # 3. Macro regime-gate: USDRUB trend adjusted by volatility
    # Detects regime shifts in macro-sensitive environments using a 40-day trend normalized by 60-day vol
    macro_diff = usdrub - SHIFT(usdrub, 40)
    macro_vol = TS_STD(macro_diff, 60)
    regime_gate = np.sign(macro_diff) * (np.abs(macro_diff) / (macro_vol + 1e-9))
    
    # 4. Signal construction: Pressure filtered by liquidity and macro regime
    # Combining these ensures we only capture high-conviction signals in favorable macro regimes
    raw_alpha = price_pressure * RANK(liquidity_filter) * regime_gate
    
    # 5. Persistence: Apply longer-horizon decay (120 days) to reduce turnover and churn
    # 120-day DECAYLINEAR provides persistence for low-churn ranking to minimize regularizer costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # 6. Final RANK to ensure cross-sectional stability and boundedness
    # Maintain the ordinal structure required for the selection book
    return RANK(smoothed_alpha)