from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: focusing on price/volume interplay
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Intraday Microstructure: VWAP-pressure
    # Measures the divergence between the close and the volume-weighted average.
    # Mean reversion pressure: if price is significantly above VWAP, it tends to revert.
    vwap_pressure = -(c - vwap) / (c + 1e-9)

    # 2. Overnight Sentiment: Gap drift
    # Quantifies the overnight information flow; normalized by the price level.
    gap = (o / (c_lag + 1e-9)) - 1.0

    # 3. Liquidity Normalization: 60-bar median turnover baseline
    # Using a stable 60-bar median scale for liquidity to reduce turnover spikes
    med_val = val.rolling(60).median()
    liquidity_scale = (val / (med_val + 1e-9)).clip(0.1, 5.0)

    # 4. Composite Alpha Generation
    # Combining reversal-based VWAP pressure and overnight trend drift.
    # Scaling the signal by liquidity to dampen noise in illiquid names.
    raw_signal = (vwap_pressure + gap) * liquidity_scale
    
    # 5. Smoothing and Ranking
    # EMA window 25 balances responsiveness and signal churn.
    # RANK ensures the output is compatible with the B2 beta-neutral projection.
    smoothed = EMA(raw_signal, 25)
    
    return RANK(smoothed)