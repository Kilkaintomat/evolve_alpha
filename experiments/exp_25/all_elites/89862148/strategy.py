from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Price Pressure normalized by volatility proxy
    # Close-VWAP divergence represents institutional execution pressure.
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Volume weighting: Abnormal turnover captures liquidity-driven reversals
    # Scaling by relative volume highlights pressure occurring on high-volume days.
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)
    weighted_pressure = pressure * abnormal_vol

    # 3. Dual-decay Signal Construction
    # Combine fast (5-bar) alpha and slow (60-bar) persistence to balance 
    # responsiveness with the turnover regularizer constraint.
    alpha_fast = DECAYLINEAR(weighted_pressure, 5)
    alpha_slow = DECAYLINEAR(weighted_pressure, 60)
    
    # Interaction with 3-day lagged market returns to capture beta-residual regimes.
    lagged_mkt = mkt_ret.shift(3).rolling(5).mean()
    combined_signal = (alpha_fast + alpha_slow) * lagged_mkt

    # 4. Final rank mapping for cross-sectional stability
    # RANK is robust to distribution shifts in volume and microstructure metrics.
    return RANK(combined_signal)