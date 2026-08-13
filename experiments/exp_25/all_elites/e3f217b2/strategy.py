from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = (c / SHIFT(c, 1)) - 1.0
    
    # 1. Microstructure: Intraday mean-reversion proxy
    # Deviation from VWAP captures liquidity-driven price displacement
    intraday_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight positioning: Volatility-scaled gap analysis
    # Scaling by 20-day return volatility prevents high-beta names from dominating
    prev_c = SHIFT(c, 1)
    vol_scale = TS_STD(ret, 20) + 1e-9
    overnight_gap = ((o - prev_c) / (prev_c + 1e-9)) / vol_scale
    
    # 3. Directional conditioning: Return-Volume correlation
    # Sign of correlation differentiates between accumulation and exhaustion phases
    vol_conviction = np.sign(TS_CORR(ret, v, 20))
    
    # 4. Signal construction: Combine components using ZSCORE for uniform contribution
    # Standardizing components prevents high-volatility features from dominating the ranking
    combined_signal = (ZSCORE(intraday_pressure) + ZSCORE(overnight_gap)) * vol_conviction
    
    # 5. Persistence: EMA smoothing to align with information half-life
    # 15-bar window aligns closer to the 22.1 decay horizon to improve signal responsiveness
    smoothed_alpha = EMA(combined_signal, 15)

    # 6. Return RANK to provide a stable, bounded cross-sectional signal for the long-only book
    return RANK(smoothed_alpha)