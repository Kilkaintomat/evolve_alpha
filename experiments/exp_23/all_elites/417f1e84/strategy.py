from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    
    # Use turnover ratio normalized by its 60-day median to reduce size/liquidity bias
    # This is more robust than raw turnover ratio for scale-independent ranking
    turnover = panel['turnover'].unstack('secid')
    liq_rel = turnover / (turnover.rolling(60).median() + 1e-9)
    
    # Calculate overnight gap signal to capture microstructure anomalies
    overnight_gap = (o / prev_c) - 1
    
    # Idiosyncratic momentum using 20-day window
    momentum = (c / c.shift(20)) - 1
    
    # Combine momentum with gap, scaled by relative liquidity to penalize low-conviction/illiquid moves
    # Adding 1e-9 to liquidity denominator ensures stability during low-trade regimes
    raw_signal = (momentum + overnight_gap) / (liq_rel + 1e-9)
    
    # Macro-conditioning: use USDRUB trend to modulate directional tilt
    # Preserving the FX trend mechanism for regime-aware positioning
    usdrub = panel['usdrub'].unstack('secid')
    fx_trend = TS_MEAN(DELTA(usdrub, 1), 20)
    
    # Scaling by FX trend to introduce regime-awareness
    conditioned_signal = raw_signal * np.sign(fx_trend)
    
    # Smoothing the signal with DECAYLINEAR to reduce noise
    # 30-bar window balances responsiveness and turnover optimization
    # Increased from 12 to 30 to align with decay horizon and stabilize the ranking
    smoothed_signal = DECAYLINEAR(conditioned_signal, 30)
    
    # Standardizing for cross-sectional stability
    return ZSCORE(smoothed_signal)