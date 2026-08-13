from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives required for gap-reversal analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    volume = panel['volume'].unstack('secid')
    
    # 1. High-frequency Gap Reversal Signal
    # overnight_gap measures the shock from previous close to today's open.
    # We target the mean reversion of this gap as a primary alpha component.
    overnight_gap = (open_p - prev_close) / (prev_close + 1e-9)
    
    # 2. Dynamic Liquidity Normalization
    # Use current-to-median volume ratio to scale the signal intensity.
    # This filters out low-liquidity spikes that lack institutional support.
    median_vol = volume.rolling(60).median()
    vol_ratio = volume / (median_vol + 1e-9)
    
    # 3. Asymmetric Wick Analysis
    # Re-orient wick signal to focus on seller/buyer exhaustion in the gap.
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    range_ = (high - low + 1e-9)
    # Focus on the 'exhaustion' tail relative to the gap direction.
    wick_signal = (high - np.maximum(open_p, close)) - (np.minimum(open_p, close) - low)
    
    # 4. Composite Signal Construction
    # Interaction between gap reversal and liquidity-adjusted wick pressure.
    # Negative sign targets mean reversion of the gap.
    raw_signal = -1 * overnight_gap * vol_ratio + (wick_signal / range_)
    
    # 5. Fast Temporal Smoothing
    # Reduced decay window to 5 bars to remain sensitive to short-term reversals.
    # This improves the information horizon and reduces autocorrelation lag.
    smoothed = DECAYLINEAR(raw_signal, 5)
    
    # 6. Final Cross-sectional Normalization
    # ZSCORE ensures stable input distribution for beta-neutral projection.
    return ZSCORE(RANK(smoothed))