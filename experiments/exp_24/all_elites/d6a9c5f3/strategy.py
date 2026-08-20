from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, EMA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series and unstack to wide (begin x secid)
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Amihud-lite (log-spread / volume) to capture liquidity friction
    # High liquidity friction (high values) often predicts reversal or reduced momentum
    spread = np.log(h / (l + 1e-9))
    illiquidity = spread / (v + 1e-9)
    
    # 2. Reversion Signal: Price vs moving mean, normalized by dynamic volatility
    # Use 12-day mean as the baseline, scaled by dynamically rolling std dev
    mid = (h + l + c) / 3
    dynamic_scale = TS_STD(mid, 20)
    reversion = (mid - TS_MEAN(mid, 12)) / (dynamic_scale + 1e-9)
    
    # 3. Path Quality: Parkinson Range Volatility (20-day) 
    # Used to penalize noisy, low-conviction regimes in the factor ranking
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # 4. Integrate components: combine reversion with liquidity and path quality
    # Use non-linear combination to favor persistent signals over transient jumps
    raw_signal = (reversion - 0.5 * ZSCORE(illiquidity)) / (parkinson + 1e-6)
    
    # 5. Decay-based Smoothing: replacing static EMA with DECAYLINEAR
    # This captures short-term information persistence more effectively than simple EMA
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Return cross-sectional rank for long-only book participation
    return RANK(smoothed)