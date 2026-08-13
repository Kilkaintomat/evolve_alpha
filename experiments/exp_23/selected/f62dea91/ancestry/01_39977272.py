from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide frame; alignment via index (begin, secid)
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: VWAP-Close divergence as liquidity pressure proxy
    # Deviation from vwap reflects institutional accumulation or distribution pressure
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Intraday Gap: Overnight gap signal (Open/Previous Close)
    # Captures mean-reversion potential following overnight news flow
    gap = (o / c_prev) - 1.0
    
    # Combine microstructure with gap; scale by lagged market conditions
    # Interaction with market_lag captures cross-sectional sensitivity to systemic shocks
    raw_signal = (vwap_spread + gap) * mkt.shift(1)

    # 3. Residualization: Remove beta to isolate stock-specific (idiosyncratic) alpha
    # Use 60-day window to align with signal responsiveness; lag beta to prevent lookahead
    beta = REGBETA(ret, mkt, 60)
    resid_signal = raw_signal - beta.shift(1) * mkt

    # 4. Smoothing: 30-bar EMA to control turnover and noise suppression
    # Reduced from 60 to 30 to improve signal sensitivity to recent price action
    smoothed = EMA(resid_signal, 30)

    # 5. Neutralization: Return Z-score to enforce cross-sectional distribution
    # ZSCORE ensures robust ranking across the liquid universe
    return ZSCORE(smoothed)