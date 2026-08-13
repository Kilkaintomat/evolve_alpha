from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, RANK, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum component: 60-day price change, liquidity-weighted to prioritize tradable liquid names
    mom = (adj_c - SHIFT(adj_c, 60)) / val

    # 2. Risk filter: Parkinson volatility (intraday price range) 
    # Used to penalize high-volatility, noisy stocks ('lottery' stocks) with non-linear scaling
    parkinson_vol = np.log(h / l)**2
    vol_penalty = SIGNEDPOWER(RANK(parkinson_vol), 1.5)
    
    # 3. Liquidity interaction: Relative turnover anomaly
    # Normalized by 60-day EMA of log-volume trend
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 60)

    # 4. Microstructure: Overnight gap component for mean-reversion
    # Captures opening price discovery dynamics independent of momentum
    gap = (o / c.shift(1)) - 1.0

    # 5. Composite signal construction
    # Rank components individually for cross-sectional stability
    # Subtracting the non-linear volatility penalty and overnight gap for reversal
    raw_signal = RANK(mom) + RANK(norm_vol) - vol_penalty - RANK(gap)

    # 6. Smoothing: Apply 10-day decay to improve responsiveness and decrease decay horizon
    # This balances signal churn while allowing faster capture of market regime shifts
    final_factor = DECAYLINEAR(raw_signal, 10)

    return final_factor