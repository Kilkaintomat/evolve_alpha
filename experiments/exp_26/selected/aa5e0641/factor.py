from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, SHIFT, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close, volume, and value to derive microstructure signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Amihud Illiquidity (30-day median)
    # Normalizing by turnover (vol/shares) to make illiquidity comparison scale-invariant
    raw_amihud = (ret.abs() / (val + 1e-9)).rolling(30).median()
    amihud = raw_amihud / (turnover.rolling(30).mean() + 1e-9)
    
    # 2. Overnight Gap: microstructure information distinct from intraday
    # Normalize gap by trailing volatility to handle different volatility regimes
    gap = (o / SHIFT(c, 1)) - 1
    gap_norm = gap / (TS_STD(gap, 20) + 1e-12)
    
    # 3. Intraday Pressure: close vs VWAP divergence
    # Represents institutional slippage or accumulation pressure.
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 4. Composite signal generation
    # Combine microstructure measures and normalize cross-sectionally.
    # Weights rebalanced to emphasize microstructure friction (Amihud) 
    # and dampen the impact of volatile intraday noise.
    raw_alpha = ZSCORE(amihud) + 0.3 * ZSCORE(gap_norm) + 0.3 * ZSCORE(intraday)
    
    # 5. Responsive Smoothing with longer decay
    # Using DECAYLINEAR(30) to filter daily microstructure spikes and reduce 
    # turnover churn, aligning with the observed ~30 bar information decay.
    smoothed = DECAYLINEAR(raw_alpha, 30)
    
    # Final ranking for beta-neutral construction.
    return RANK(smoothed)