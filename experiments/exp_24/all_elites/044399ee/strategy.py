from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, EMA, TS_CORR, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP Gap captures institutional price-volume interplay
    # Deviation from vwap is a classic indicator of intraday pressure
    vwap_gap = (c - vwap) / (c + 1e-9)

    # 2. Flow Signal: Correlation of volume and price rank over a 20-day window
    # Using 20 days instead of 3 reduces noise and turnover (Insight: strategy_mutation)
    rh = RANK(h)
    rv = RANK(v)
    vol_price_corr = TS_CORR(rh, rv, 20)

    # 3. Volatility Scaling: Inverse volatility of returns to manage drawdowns
    # Provides exposure adjustment during turbulent regimes (Insight: risk_management)
    vol = TS_STD(ret, 20)
    inv_vol = 1.0 / (vol + 1e-9)

    # 4. Composite Alpha: Combine microstructure gap, correlation, and scale by inv_vol
    # Using ZSCORE instead of RANK to keep signal intensity (Insight: threshold_tuning)
    flow_signal = vwap_gap * vol_price_corr
    alpha_raw = ZSCORE(flow_signal) * ZSCORE(inv_vol)

    # 5. Smoothing: Apply EMA to further reduce turnover regularizer penalty
    # Maintaining a persistent signal for better long-term performance
    return EMA(alpha_raw, 10)