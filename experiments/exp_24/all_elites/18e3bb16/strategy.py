from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP divergence (mean-reversion of price pressure)
    # Captures immediate price discovery stress, smoothed to retain signal durability
    price_pressure = (c - vw) / (c + 1e-9)

    # 2. Mean Reversion: 20-day return reversal
    # Captures medium-term mean reversion, more robust to T+1 lag than 5-day signals
    reversal = -1.0 * ret.rolling(20).mean()

    # 3. Risk Normalization: Smoothed Parkinson volatility
    # Using EWMA to dampen volatility noise and ensure stable scaling during regime shifts
    parkinson_vol = ((h - l) / (c + 1e-9))**2
    vol_norm = EMA(parkinson_vol, 20) + 1e-9

    # 4. Integrate signals: Combine pressure and reversal with vol-scaling
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(reversal)) / vol_norm

    # 5. Beta-neutralization: Remove market beta exposure
    # Isolate idiosyncratic alpha to improve beta-neutral book performance (B2)
    beta = REGBETA(ret, mkt, 60)
    res_alpha = raw_signal - (beta.shift(1) * mkt)

    # 6. Apply final rank
    # Cross-sectional rank ensures neutral long-only exposure per bar
    return RANK(res_alpha)