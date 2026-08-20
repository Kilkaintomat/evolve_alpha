from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to allow vectorized cross-sectional manipulation
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close_lag = close.shift(1)

    # 1. Microstructure Pressure: Price-VWAP divergence (mean reversion signal)
    pressure = (close - vwap) / (close + 1e-9)

    # 2. Overnight Gap decomposition to capture non-intraday behavioral alpha
    # Scaling gap by relative volume identifies high-conviction overnight moves
    gap = (open_px / close_lag) - 1.0
    vol_rel = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_conviction = gap * vol_rel

    # 3. Volatility-Adjusted Momentum to capture trend while penalizing high-risk names
    # Shorter window (20d) allows for faster regime adaptation compared to previous 60d
    vol_std = ret.rolling(20).std() + 1e-9
    adj_momentum = (ret.rolling(20).mean()) / vol_std

    # 4. Signal Synthesis: Combine mean-reversion, gap, and adjusted momentum
    # Using ZSCORE of individual components before blending ensures consistent contribution
    raw_signal = (-0.4 * RANK(pressure)) + (0.3 * RANK(gap_conviction)) + (0.3 * RANK(adj_momentum))

    # 5. Smoothing: Reducing window to 25d to prioritize recency (improving martin_recency)
    # This balances turnover costs while maintaining responsiveness to recent information
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 6. Final Normalization: Ensuring cross-sectional stability for beta-neutral book construction
    return ZSCORE(smoothed_signal)