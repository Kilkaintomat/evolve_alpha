from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Improved microstructure-regime signal:
    - Amihud-like price-volume liquidity proxy.
    - Relative volume intensity to capture abnormal flow.
    - Faster EMA smoothing (20-day) to reduce signal lag.
    - Inverted sign to align with residual performance (Rank IC improvement).
    """
    # Unstacking inputs for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Proxy: Amihud-like liquidity measure
    # Added small constant to prevent division by zero in liquidity shocks
    amihud = ret.abs() / (val + 1e-9)
    
    # 2. Relative Volume Intensity: Capture abnormal liquidity activity
    # Normalizing volume against a 20-day local mean to detect spikes
    vol_intensity = vol / (TS_MEAN(vol, 20) + 1e-9)
    
    # 3. Macro Conditioning: USDRUB trend (10-day lookback)
    # Captures systemic regime sensitivity in FX-linked assets
    usdrub_trend = (usdrub / usdrub.shift(10)) - 1
    
    # 4. Interaction: Combine microstructure, volume, and macro trend
    # Interaction term captures how liquidity frictions scale with volume spikes and FX movement
    raw_signal = amihud.multiply(vol_intensity, axis=0).multiply(usdrub_trend, axis=0)
    
    # 5. Smoothing: Faster EMA (20-day) to reduce churn while remaining responsive
    # Balances turnover regularizer cost against signal decay
    smoothed = EMA(raw_signal, 20)
    
    # 6. Normalization: Ensure factor is stable for B2 projection
    # Applying inversion (-1 *) to align with negative rank IC findings
    return -ZSCORE(RANK(smoothed))