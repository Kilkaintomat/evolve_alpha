from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Using ZSCORE preserves cross-sectional volatility for better beta-neutral scaling
    pressure = ZSCORE((close - vwap) / (close + 1e-9))
    
    # 2. Institutional Trend: Volume-weighted return
    # Using 20d DECAYLINEAR instead of 60d EMA to improve recency and signal persistence
    trend = DECAYLINEAR(ret * vol, 20) / (DECAYLINEAR(vol, 20) + 1e-9)
    trend_norm = ZSCORE(trend)
    
    # 3. Macro Regime Filter: Capture USDRUB-driven risk shifts
    # Trend of FX acts as a multiplier for microstructure signal validity
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_factor = np.tanh(fx_trend * 10)
    
    # 4. Signal Synthesis: Combine pressure and trend with macro-gating
    # Rebalance to emphasize microstructure persistence over crowded momentum
    raw_signal = (-pressure + trend_norm) * regime_factor
    
    # 5. Final Normalization: Ensure factor is cross-sectionally stable for B2 projection
    # Aggressive ZSCORE on final output to ensure the B2 book allocates efficiently
    return ZSCORE(raw_signal)