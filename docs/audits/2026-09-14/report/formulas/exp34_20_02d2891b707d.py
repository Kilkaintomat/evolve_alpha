from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, REGBETA, ZSCORE, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use 20-bar channel for faster momentum responsiveness
    lookback = 20
    channel_min = TS_MIN(lo, lookback)
    channel_max = TS_MAX(h, lookback)
    stoch = (c - channel_min) / (channel_max - channel_min + 1e-12)

    # Range-based volatility scaler to capture intraday noise
    # More stable than return volatility for signal intensity adjustment
    vol_scaler = 1.0 / (TS_STD((h - lo) / (c + 1e-12), 20) + 1e-12)
    scaled_signal = stoch * vol_scaler

    # Beta-neutralization with 25-bar window for faster adaptation
    beta = REGBETA(scaled_signal, mkt, 25)
    neutral_signal = scaled_signal - (beta.shift(1) * mkt)

    # Normalize final signal using ZSCORE for cross-sectional ranking consistency
    # Rank-based scaling helps mitigate influence of extreme price movements
    return ZSCORE(neutral_signal)