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
    
    # 1. Microstructure: Normalized VWAP deviation
    # Capture price exhaustion relative to the daily volume-weighted average
    price_pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Liquidity conditioning: Amihud-style liquidity metric
    # Use daily return magnitude scaled by ruble turnover to estimate market impact
    ret = (close / SHIFT(close, 1)) - 1.0
    illiquidity = np.abs(ret) / (value + 1e-9)
    liquidity_filter = 1.0 / (TS_MEAN(illiquidity, 20) + 1e-9)
    
    # 3. Macro regime-gate: USDRUB trend adjusted by volatility
    # Detects regime shifts in macro-sensitive environments
    macro_diff = usdrub - SHIFT(usdrub, 40)
    macro_vol = TS_STD(macro_diff, 60)
    regime_gate = np.sign(macro_diff) * (np.abs(macro_diff) / (macro_vol + 1e-9))
    
    # 4. Signal construction: Pressure filtered by liquidity and macro regime
    # Combining these ensures we only capture high-conviction signals in favorable macro regimes
    raw_alpha = price_pressure * liquidity_filter * regime_gate
    
    # 5. Persistence: Apply long-horizon decay to reduce turnover
    # 60-day DECAYLINEAR provides the necessary persistence for low-churn ranking
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final RANK to ensure cross-sectional stability and boundedness
    # This maintains the ordinal structure required for the selection book
    return RANK(smoothed_alpha)