from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price and volume components for cross-sectional operations
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # 1. Stochastic Oscillator (%K style)
    # Window 20 (2 trading days) to capture idiosyncratic mean-reversion ranges
    w_stoch = 20
    low_min = TS_MIN(l, w_stoch)
    high_max = TS_MAX(h, w_stoch)
    # Calculate raw oscillator without early ZSCORE to preserve local dynamics
    raw_osc = (c - low_min) / (high_max - low_min + 1e-8)
    
    # 2. Relative Volume Shock conviction
    # Ratio of short-term (5-bar) volume to long-term (500-bar) liquidity baseline
    # This identifies high-conviction moves as per [new_mechanism_search] insight
    v_short = TS_MEAN(v, 5)
    v_long = TS_MEAN(v, 500)
    vol_conviction = v_short / (v_long + 1e-8)
    
    # 3. Combine price range with volume conviction
    # Weighting the oscillator by log volume shocks to emphasize liquidity-backed signals
    signal = raw_osc * LOG(1 + vol_conviction)
    
    # 4. Fast Smoothing and Decay
    # Shortened windows (4 bars) to improve responsiveness to MOEX hourly reversals
    # Replaces the lag-heavy 10-bar windows from Parent 1
    smooth_signal = SMA_CN(signal, 4, 1)
    decayed_signal = DECAYLINEAR(smooth_signal, 4)
    
    # 5. Final Normalization
    # Applying ZSCORE at the very end to maximize signal resolution per [normalization_bottleneck]
    # RANK ensures stability in the B2 tail membership logic
    factor = ZSCORE(RANK(decayed_signal))
    
    return factor