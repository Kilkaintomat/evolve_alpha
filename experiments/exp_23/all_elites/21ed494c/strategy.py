from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and turnover data to build microstructure signals
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP Deviation
    # Captures price pressure by measuring divergence between close and VWAP.
    vwap_spread = (vw - c) / (c + 1e-8)

    # 2. Relative Volume normalization
    # Identifies abnormal trading activity, filtering signal noise from low-liquidity bars.
    rel_vol = vol / TS_MEAN(vol, 60)
    signal = vwap_spread * rel_vol

    # 3. Dynamic volatility scaling
    # Use 20-bar EMA to normalize across volatility regimes, improving path quality.
    vol_adj = EMA(ret.abs(), 20)
    scaled_signal = signal / (vol_adj + 1e-8)

    # 4. Smoothing to balance responsiveness and turnover
    # Apply a short-window EMA to reduce high-frequency noise and lower turnover cost.
    smoothed_signal = EMA(scaled_signal, 10)

    # 5. Final cross-sectional normalization
    # ZSCORE ensures robust output for the long-only book, preserving relative rankings.
    return ZSCORE(smoothed_signal)