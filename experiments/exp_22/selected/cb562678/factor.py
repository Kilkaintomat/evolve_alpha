from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, EMA, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations per secid
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)

    # 1. Momentum: 60-day trend normalized by trading value for liquidity relevance
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Abnormal Volume: Log-ratio of current volume to 20-day EMA, Z-scored for cross-sectional stability
    avg_vol_20 = EMA(vol, 20)
    abnormal_vol = ZSCORE(np.log(vol / avg_vol_20))

    # 3. Microstructure A: VWAP divergence (mean-reversion signal)
    vwap_divergence = close / vwap - 1

    # 4. Microstructure B: Overnight gap (open/prev_close - 1) captures intraday shift
    gap = (open_p / prev_close) - 1

    # 5. Composite Alpha Construction
    # Combine momentum, abnormal volume, and microstructure features
    # We subtract gap and vwap_divergence to favor mean-reversion in microstructure
    raw_signal = (RANK(mom) * RANK(abnormal_vol)) - RANK(vwap_divergence) - RANK(gap)

    # 6. Scaling and Smoothing
    # Normalize the final signal to broaden distribution (SCALE) and dampen turnover (EMA)
    final_factor = EMA(SCALE(raw_signal), 20)

    return final_factor