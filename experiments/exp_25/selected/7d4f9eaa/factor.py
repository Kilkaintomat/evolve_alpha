from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_MEAN, TS_STD, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion pressure)
    pressure = (close / vwap) - 1.0
    
    # 2. Intraday Gap: Capture overnight information asymmetry
    gap = (open_p / prev_close) - 1.0
    
    # 3. Volume Exhaustion: High relative volume as a contrarian signal
    # Inverting the ratio (mean/curr) to identify exhaustion versus trend-following
    avg_vol = TS_MEAN(vol, 60)
    volume_exhaustion = (avg_vol / (vol + 1e-9))
    
    # 4. Volatility Penalty: Avoid high-vol lottery stocks that increase drawdown
    # Dividing by rolling std dev to favor stable execution profiles
    vol_penalty = TS_STD(close, 20) / close
    
    # 5. Composite Signal integration
    # Combining pressure and gap, adjusted for volume exhaustion and vol-stability
    raw_signal = (pressure + gap) * volume_exhaustion / (vol_penalty + 1e-9)
    
    # 6. Apply EMA smoothing to reduce churn and signal noise
    # 10-bar EMA provides a target for turnover regulation (~10x)
    smoothed_signal = EMA(raw_signal, 10)
    
    # Final cross-sectional ranking
    # Return the ranked signal to be used as a long-only Alpha factor
    return RANK(ZSCORE(smoothed_signal))