from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures to wide formats for cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta to neutralize market exposure; estimate over 250-bar rolling window
    beta = REGBETA(ret, mkt_ret, 250)
    # Compute beta-residual return to isolate stock-specific skill
    residual_ret = ret - beta * mkt_ret
    
    # Microstructure: Overnight Gap (Open/PrevClose) and Intraday Liquidity pressure (VWAP/Close)
    # Normalizing via ZSCORE ensures cross-sectional robustness and improves RankIC stability
    gap = ZSCORE(o / prev_c - 1)
    liquidity_pressure = ZSCORE(vwap / c - 1)
    
    # Combine signals: Momentum (residual) combined with microstructure mean-reversion signals
    # Using a 50-bar mean to stabilize the long-term trend component while keeping liquidity fast
    signal = TS_MEAN(residual_ret, 50) + 0.5 * gap + 0.5 * liquidity_pressure
    
    # Apply RANK to ensure the final output is a cross-sectional ordering
    return RANK(signal)