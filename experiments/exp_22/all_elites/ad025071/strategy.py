from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, EMA, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    prev_close = SHIFT(close, 1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day price trend
    mom = (adj_c - SHIFT(adj_c, 60))

    # 2. Abnormal Volume: Captures liquidity shocks, Z-scored for cross-sectional robustness
    avg_vol_20 = EMA(vol, 20)
    abnormal_vol = ZSCORE(np.log(vol / avg_vol_20))

    # 3. Microstructure: VWAP divergence and overnight gap
    vwap_divergence = close / vwap - 1
    gap = open_p / prev_close - 1

    # 4. Composite Alpha Interaction
    # Combine momentum, liquidity, reversal, and overnight gaps
    # Using ZSCORE/RANK for signal combination stability
    raw_signal = (RANK(mom) * abnormal_vol) - RANK(vwap_divergence) + RANK(gap)

    # 5. Scaling and Smoothing
    # Apply SCALE to broaden distribution and 5-day EMA to reduce latency
    final_factor = EMA(SCALE(raw_signal), 5)

    return final_factor