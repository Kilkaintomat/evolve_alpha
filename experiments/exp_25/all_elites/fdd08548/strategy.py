from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Overnight vs Intraday Return Decomposition
    # Capture overnight gap and intraday trend as separate alpha signals
    overnight_ret = (open_p - prev_close) / (prev_close + 1e-9)
    intraday_ret = (close - open_p) / (open_p + 1e-9)
    
    # 2. VWAP Pressure for Microstructure Reversal
    # Measures intraday price deviation from volume-weighted average
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Liquidity/Volume Normalization
    # Normalize volume to identify abnormal activity relative to 60-day mean
    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 4. Integrate and ZSCORE for balanced contribution
    # Summing components after ZSCORE prevents bias toward high-magnitude signals
    raw_alpha = ZSCORE(overnight_ret) - ZSCORE(intraday_ret) - ZSCORE(vwap_pressure)
    
    # 5. Faster Decay to improve info capture
    # EMA with 10-bar window replaces long-horizon smoothing to reduce lag
    smoothed_alpha = EMA(raw_alpha, 10)
    
    # 6. Final cross-sectional ranking for long-only book
    return RANK(smoothed_alpha)