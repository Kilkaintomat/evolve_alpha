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
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volatility scalar for normalization (21-day window)
    # Prevents high-vol stocks from dominating the ranking
    vol_scale = TS_STD(ret, 21) + 1e-9
    
    # 2. Microstructure: Normalized intraday mean-reversion proxy
    # Deviation from VWAP captures liquidity-driven price displacement
    intraday_pressure = ((c / vwap) - 1.0) / vol_scale
    
    # 3. Overnight positioning: Volatility-scaled gap analysis
    # Captures risk premiums and news leakage
    prev_c = SHIFT(c, 1)
    overnight_gap = ((o / prev_c) - 1.0) / vol_scale
    
    # 4. Amihud illiquidity proxy (1 / (|ret| / value))
    # Bias against stocks with high price-impact costs
    amihud = val / (ret.abs() + 1e-9)
    liquidity_filter = ZSCORE(amihud)
    
    # 5. Directional conditioning: Return-Volume correlation
    # Sign of correlation differentiates between accumulation and exhaustion
    vol_conviction = np.sign(TS_CORR(ret, v, 20))
    
    # 6. Signal construction: Combined components using ZSCORE
    # Standardizing components ensures stable cross-sectional cross-talk
    combined_signal = (ZSCORE(intraday_pressure) + ZSCORE(overnight_gap) + 0.5 * liquidity_filter) * vol_conviction
    
    # 7. Persistence: EMA smoothing (15-bar window)
    # Aligned with the information decay horizon to reduce turnover
    smoothed_alpha = EMA(combined_signal, 15)

    # Return RANK to provide a stable, bounded cross-sectional signal
    return RANK(smoothed_alpha)