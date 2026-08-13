from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, TS_STD, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for microstructure and liquidity analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # 1. Capture Microstructure Gap (Overnight information flow)
    # Normalized by 60-bar volatility to ensure robustness against transient spikes
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_vol = TS_STD(gap, 60) # Extended window to 60 days for stability
    norm_gap = gap / (gap_vol + 1e-9)

    # 2. VWAP Pressure as a mean-reversion signal
    # Deviation from vwap is a classic indicator of transient liquidity imbalances
    pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 3. Liquidity conditioning: persistent turnover-weighted signal
    # Using 60-day average turnover ensures the alpha is derived from stable activity
    liquidity_filter = ZSCORE(TS_MEAN(v, 60))

    # 4. Composite non-linear signal construction
    # Inverted sign (-1.0) because original RankIC was negative, implying mean-reversion/contrarian alpha
    # We combine normalized gap and price pressure to capture both intraday liquidity exhaustions
    raw_signal = -1.0 * (norm_gap * liquidity_filter + ZSCORE(pressure))

    # 5. Temporal smoothing: DECAYLINEAR to enforce persistence and reduce turnover cost
    # Increased to 90-bar window to significantly slow down rank churn towards 10x target
    smoothed = DECAYLINEAR(raw_signal, 90)

    # 6. Final cross-sectional ranking
    # Returning rank to ensure cross-sectional robustness across the 50-stock universe
    return RANK(smoothed)