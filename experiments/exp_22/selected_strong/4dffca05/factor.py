from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data to cross-sectional frames
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Price efficiency score: 60-day recency of high (Aroon-like dynamic)
    # Captures trend persistence in a stable 60-bar window
    price_eff = IMAX(h, 60) / 60.0

    # Abnormal volume: Log-transformed ratio to 60-day moving average
    # Mitigates extreme volume outliers that distort factor rankings
    vol_ma = SMA_CN(v, 60, 1)
    abnormal_vol = np.log((v / vol_ma.replace(0.0, np.nan)).clip(0.1, 10.0))

    # Volatility normalization: 60-day rolling STD of returns
    # Extended window (vs 20-day) prevents sensitivity to short-term spikes
    vol = TS_STD(ret, 60)
    
    # Factor assembly: liquidity-aware price momentum
    # Interaction of trend-efficiency and volume intensity normalized by risk
    raw_signal = RANK(price_eff) * RANK(abnormal_vol) / (vol + 1e-9)

    # Temporal smoothing: 10-day linear decay to reduce churn
    # Addresses high signal turnover (110.3) by enforcing persistence
    return DECAYLINEAR(RANK(raw_signal), 10)