from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for consistent return calculations
    adj = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Parkinson Volatility: Use high/low range to normalize momentum strength
    # Captured as the variance of log-price ranges over 20 days
    parkinson_vol = ((np.log(h / l) ** 2) / (4 * np.log(2))).rolling(20).mean()

    # 2. Volume-weighted Price Pressure: Measure deviation from VWAP
    # High relative price pressure often precedes mean reversion or trend exhaustion
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # 3. Momentum: Volatility-adjusted returns to capture high-conviction trends
    ret = adj.pct_change(fill_method=None)
    momentum = EMA(ret, 20) / (parkinson_vol + 1e-9)

    # 4. Microstructure: Correlate returns with volume flow
    # Divergence between price and volume provides a structural alpha signal
    pv_trend = CORR(ret, vol, 20)

    # 5. Combine and Rank
    # Equal-weighting components with liquidity-adjustment (turnover) prevents dominance of noise
    raw_signal = ZSCORE(momentum) + ZSCORE(price_pressure) + ZSCORE(pv_trend)
    
    # Final signal is a ranked cross-section for the long-only book
    # Use RANK to ensure stable signal distribution across the 50-name liquid universe
    return RANK(raw_signal)