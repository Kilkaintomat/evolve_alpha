from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SCALE, DECAYLINEAR, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-Residualized Amihud-Liquidity-Adjusted Reversal
    # Measures return relative to ruble turnover; isolated from market beta via REGBETA.
    ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    residual_ret = ret - beta * mkt_ret
    amihud = residual_ret.abs() / (val + 1e-6)
    reversal = -1.0 * RANK(residual_ret / (EMA(amihud, 5) + 1e-9)) # Shorter window for reversal
    
    # 2. Parkinson Volatility-Normalized Momentum (60-day window)
    # Uses Parkinson range (H/L) to capture intraday volatility spikes without raw volume noise.
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
    mom = RANK(ret.rolling(60).sum() * vol_damp) # 60-day momentum for trend persistence
    
    # 3. Overnight Gap Component
    # Captured as mean-reversion with a negative sign to reflect opening-reversal anomalies.
    gap = (o - c.shift(1)) / c.shift(1)
    
    # 4. Composite signal construction
    # Combining reversal, volatility-adjusted momentum, and gap signals.
    raw_signal = reversal + mom - RANK(gap)
    
    # 5. Final decay smoothing
    # Shortened to 5 bars to improve responsiveness to short-term alpha decay.
    return DECAYLINEAR(SCALE(raw_signal), 5)