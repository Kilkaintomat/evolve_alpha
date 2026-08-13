from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and regime analysis
    c = panel['close'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Regime filter based on FX vol to dampen activity in high-shock regimes
    # This macro-conditioning helps reduce style correlation with pure momentum
    fx_vol = TS_STD(usdrub.pct_change(), 60)
    regime_filter = 1.0 / (fx_vol + 1e-6)

    # Signal 1: Relative buying support (Low/Close).
    # Using 120-bar window to capture structural rather than tactical mean-reversion
    support_ratio = l / c
    support_rank = TS_RANK(support_ratio, 120)

    # Signal 2: Microstructure pressure (Close/VWAP deviation).
    # Measures execution pressure; 120-bar window reduces noise susceptibility
    pressure = c / vwap
    pressure_rank = TS_RANK(pressure, 120)

    # Combine signals: Rank difference represents persistent microstructure divergence
    # Rank summation ensures cross-sectional stability and outlier robustness
    raw_signal = (RANK(support_rank) - RANK(pressure_rank)) * regime_filter

    # Apply DECAYLINEAR smoothing with 120-bar horizon to minimize churn
    # This directly addresses the high turnover penalty (54.9 -> ~15-20)
    smoothed_factor = DECAYLINEAR(raw_signal, 120)

    # Final ranking for stable cross-sectional positioning
    return RANK(smoothed_factor)