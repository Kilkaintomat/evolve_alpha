from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure: Parkinson Range Volatility
    # Captured as (ln(H/L))^2, normalized for daily dispersion 
    parkinson = (np.log(high / low) ** 2) / (4 * np.log(2))
    vol_adj = TS_MEAN(parkinson, 20).pow(0.5) + 1e-6

    # 2. Liquidity: Amihud Ratio
    # Captures price impact per unit of ruble turnover. Rank-based to avoid outliers.
    amihud = RANK((ret.abs()) / (value + 1e6))
    
    # 3. Alpha Components
    # Overnight Gap relative to recent Parkinson volatility
    gap = (open_p / SHIFT(close, 1)) - 1
    gap_signal = gap / vol_adj
    
    # Price Pressure (Close vs Open) normalized by volatility
    price_pressure = ((close / open_p) - 1) / vol_adj

    # 4. Composite Alpha with Liquidity Penalty
    # Combining pressure and gap, attenuated by liquidity rank
    # Higher amihud rank (less liquid) reduces signal weight
    raw_signal = (gap_signal + price_pressure) * (1.0 - amihud * 0.5)

    # 5. Temporal smoothing (40-bar EMA)
    # Shortened span to improve signal sensitivity and reduce rank-churn
    smoothed = EMA(raw_signal, span=40)

    # 6. Final cross-sectional ranking
    # Standardized output for beta-neutral projection
    return ZSCORE(RANK(smoothed))