from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Calculate overnight gap and intraday return
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # Parkinson range proxy: ln(H/L)^2
    # Using SHIFT(1) to avoid potential look-ahead bias from concurrent H/L usage
    parkinson = SHIFT(np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2) + 1e-9), 1)

    # Volume-based liquidity conditioning to filter out low-conviction noise
    # Median turnover helps stabilize liquidity weights across different market regimes
    liquidity_weight = vol / (vol.rolling(60).median() + 1e-9)

    # Combine gap and momentum relative to volatility and liquidity
    # The volume scaling ensures that the signal focuses on stocks with active trading participation
    raw_signal = ((overnight_gap + intraday_ret) / (parkinson + 1e-9)) * liquidity_weight

    # Smoothing window increased to 45 to reduce turnover and align with T+1 execution
    smoothed_signal = EMA(raw_signal, 45)

    # Final cross-sectional normalization to ensure stable ranking
    return ZSCORE(smoothed_signal)