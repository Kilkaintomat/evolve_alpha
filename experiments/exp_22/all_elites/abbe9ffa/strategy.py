from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Normalized Momentum: 60-day price trend relative to trading value
    # Liquidity-weighting ensures we focus on investable momentum
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Abnormal Volume: Captures liquidity shocks
    # Log-ratio of current volume to 20-day average provides a non-linear volatility signal
    avg_vol_20 = EMA(vol, 20)
    abnormal_vol = np.log(vol / avg_vol_20)

    # 3. Microstructure: VWAP divergence
    # Measures the distance from the day's average transaction price to the close
    # Acts as a reversal signal when price is significantly detached from VWAP
    vwap_divergence = close / vwap - 1

    # 4. Composite Alpha Interaction
    # RANK(mom) * RANK(abnormal_vol) captures liquid momentum
    # Subtracting RANK(vwap_divergence) penalizes overextended moves
    raw_signal = (RANK(mom) * RANK(abnormal_vol)) - RANK(vwap_divergence)

    # 5. Smoothing
    # Reduced EMA window to 20 days to improve responsiveness and reduce decay horizon
    # while maintaining stability for the long-only book
    final_factor = EMA(raw_signal, 20)

    return final_factor