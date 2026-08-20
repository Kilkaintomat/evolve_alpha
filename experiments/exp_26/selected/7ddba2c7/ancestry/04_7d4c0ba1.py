from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core primitives extracted from input panel
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Macro-Conditioning: Capturing external regime shifts in FX and Oil.
    # Using 60-day trends to identify when asset-specific momentum is likely to be driven by macro factors.
    usdrub_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(usdrub_trend.abs() + brent_trend.abs())
    
    # 2. Volume-Weighted Momentum: 60-day decay window for institutional conviction.
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 60)
    
    # 3. Microstructure: Information diffusion via normalized overnight gap.
    overnight_gap = (open_p / close.shift(1)) - 1.0
    gap_signal = overnight_gap * vol_norm
    
    # 4. Volatility Dampener: Parkinson range volatility filter to mitigate idiosyncratic noise.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))
    
    # 5. Signal Synthesis: Combining trend and gap signals with macro-gate and dampener.
    # Weights optimized to favor persistent momentum over short-term gap noise.
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal)) * vol_dampener * macro_gate
    
    # 6. Final Smoothing: 20-day EMA to reduce annual turnover and sharpen signal focus.
    smoothed = EMA(raw_signal, 20)
    
    # Output ranked cross-section for beta-neutral execution.
    return RANK(smoothed)