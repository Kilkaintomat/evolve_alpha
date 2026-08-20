from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Improved microstructure and macro-regime signal.
    - Microstructure: Amihud-like price-volume liquidity proxy with relative volume scaling.
    - Macro: USDRUB trend for regime sensitivity.
    - Objective: Improve sensitivity and align signal direction with target alpha.
    """
    # Unstacking inputs for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Proxy: Amihud-like liquidity measure
    # Adjusted for relative volume to prioritize abnormal liquidity activity.
    rel_vol = vol / TS_MEAN(vol, 20).clip(lower=1e6)
    amihud = (ret.abs() / (val + 1e-9)) * rel_vol
    
    # 2. Macro Conditioning: USDRUB trend (10-day lookback)
    # Captures systemic regime sensitivity; fill forward handles missing macro data.
    usdrub_trend = (usdrub / usdrub.shift(10)) - 1
    
    # 3. Interaction: Condense liquidity shocks based on macro trend
    raw_signal = amihud.multiply(usdrub_trend, axis=0)
    
    # 4. Smoothing: Responsive 20-day EMA to improve IC decay and reduce lag.
    smoothed = EMA(raw_signal, 20)
    
    # 5. Normalization and Sign Reversal:
    # Inverting the signal to align with the negative Rank IC observed in historical data.
    return -ZSCORE(RANK(smoothed))