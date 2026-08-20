from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and liquidity data
    # Using adj_close for return calculations to account for corporate actions
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Overnight gap reversal: gap is defined as (open_t - close_t-1) / close_t-1
    # Reversing this gap captures mean-reversion patterns in opening auctions
    prev_close = SHIFT(close, 1)
    gap = (open_p - prev_close) / prev_close
    gap_signal = -1.0 * EMA(gap, 20) # Smooth over 20 bars to increase stability
    
    # Liquidity-adjusted intraday price pressure: VWAP vs Close
    # A persistent divergence often signals temporary liquidity exhaustion
    vwap_pressure = (vwap - close) / close
    vol_ma = TS_MEAN(volume, 60)
    # Normalize pressure by relative volume to highlight anomaly in liquid names
    liquidity_signal = -1.0 * ZSCORE(vwap_pressure * (volume / vol_ma))
    
    # Combine signals with weights, applying ZSCORE to enforce cross-sectional ranking
    # The hybrid factor captures both gap mean-reversion and intraday liquidity anomalies
    combined = 0.6 * gap_signal + 0.4 * liquidity_signal
    
    return ZSCORE(combined)