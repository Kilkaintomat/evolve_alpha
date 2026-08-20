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
    vol_mean = TS_MEAN(vol, 40)
    flow = TS_SUM(ret * (vol - vol_mean), 30)
    
    # 4. Long-term structural trend
    # Adding a 252-day trend filter provides regime awareness and stabilizes ranking
    trend = ret.rolling(252).mean()
    
    # 5. Composite interaction: Gap signal scaled by institutional flow, liquidity, and trend
    # Trend filtering helps the alpha persist longer and reduces sensitivity to noise
    raw_signal = (gap * flow * trend) / (amihud + 1e-9)
    
    # 6. Temporal Decay: Increased to 90-bar DECAYLINEAR
    # Forces smoother positioning to reduce turnover and transaction costs
    smoothed = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking provides stable inputs for beta-neutral projection
    # Smoothing and ranking ensures the factor is robust to outliers and transaction churn
    return RANK(smoothed)