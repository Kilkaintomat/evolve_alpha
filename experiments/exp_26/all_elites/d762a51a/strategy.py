from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations across secid
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Path Quality: Parkinson Range Volatility
    # Measures the true range of price movement intraday, resistant to noise
    log_range = np.log(high / (low + 1e-9))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)

    # 2. Volume-weighted Momentum
    # Captures trend persistence scaled by liquidity to avoid low-conviction signals
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 3. Microstructure Alpha: Momentum normalized by the Parkinson range
    # This interaction penalizes high-volatility momentum, focusing on smooth trenders
    raw_signal = vw_ret / (parkinson_vol + 1e-9)

    # 4. Smoothing for Turnover Control
    # EMA(60) balances signal responsiveness with the desired low turnover (>0.85 autocorr)
    smoothed = EMA(raw_signal, 60)

    # 5. Final RANK transformation
    # RANK enforces cross-sectional stationarity, crucial for the B2 projection's stability
    return RANK(smoothed)