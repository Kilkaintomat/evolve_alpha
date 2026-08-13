from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Structural Alpha: 120-day Amihud Illiquidity to capture liquidity risk premium
    # This introduces a non-price-momentum component to reduce style overlap
    amihud = (ret.abs() / (val + 1e-9)).rolling(120).mean()
    
    # 2. Conviction-Weighted Trend: Use volume-weighted returns
    # Use 60-day EMA for smoother signals and lower turnover compared to 20-day windows
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_norm, 60)
    
    # 3. Microstructure Filter: Close-to-VWAP divergence (using EMA to dampen noise)
    # Divergence captures mean-reversion tendencies that complement the trend signal
    vwap = panel['vwap'].unstack('secid')
    micro_reversion = EMA((close / (vwap + 1e-9)) - 1.0, 20)
    
    # 4. Signal Synthesis
    # Combine trend, reversion, and the new liquidity anomaly
    # ZSCORE ensures each component contributes to the cross-sectional ranking
    raw_signal = 0.5 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) - 0.2 * ZSCORE(amihud)
    
    # Final Ranking: Output for beta-neutral index/residual construction
    # RANK ensures robustness against outliers and consistent cross-sectional distribution
    return RANK(raw_signal)