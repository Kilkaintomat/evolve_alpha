from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Microstructure: Overnight gap (log return from close to open)
    # Captures overnight information diffusion, a source of persistent alpha.
    gap = np.log(o / SHIFT(c, 1))
    
    # Squashing the gap signal using Tanh to prevent extreme outliers
    # from dominating the cross-sectional rank (noise reduction).
    squashed_gap = np.tanh(gap)

    # Relative volume: Ratio of current turnover to 60-bar historical mean.
    # Captures liquidity/demand shocks. Added eps to prevent division by zero.
    vol_mean = v.rolling(60).mean()
    rel_vol = (v / (vol_mean + 1e-6))
    
    # Interaction: Combining gap-momentum with relative liquidity.
    # Using ZSCORE to normalize inputs before interaction to prevent scale bias.
    raw_signal = ZSCORE(squashed_gap) * ZSCORE(rel_vol)

    # Smoothing: Using a 60-bar EMA window to ensure low-churn and stability
    # This directly addresses the high signal_turnover_ann penalty.
    smoothed_signal = EMA(raw_signal, 60)

    # Final ranking for the long-only book
    return RANK(smoothed_signal)