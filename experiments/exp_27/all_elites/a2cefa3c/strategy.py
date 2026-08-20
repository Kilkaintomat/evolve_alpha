from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Gap-Response mechanism (overnight returns)
    # Capturing overnight information that persists into the trading session
    gap = (o / c_prev) - 1

    # 2. Amihud Liquidity: Capture price impact per unit of ruble turnover
    # Expanded lookback to 40 bars to stabilize the liquidity denominator
    amihud = (ret.abs() / (val + 1e-6)).rolling(40).mean()
    
    # 3. Institutional Flow: Signed Volume-Weighted Return
    # Using volume deviation from mean to isolate institutional participation
    vol_mean = TS_MEAN(vol, 20)
    flow = TS_SUM(ret * (vol - vol_mean), 20)
    
    # 4. Composite interaction: Gap signal scaled by institutional flow and liquidity
    # This interaction isolates institutional drift from noise
    raw_signal = (gap * flow) / (amihud + 1e-9)
    
    # 5. Temporal Decay: Increased to 60-bar DECAYLINEAR
    # Forces smoother positioning to reduce turnover and transaction costs
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    # RANK keeps the signal robust to outliers and simple for the projection engine
    return RANK(smoothed)