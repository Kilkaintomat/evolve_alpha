from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, CORR, SIGNEDPOWER, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Overnight gap component: capture information arrival before market open
    gap = (open_p / close_prev) - 1
    
    # 2. Daily flow analysis: correlation between returns and volume
    # Measures if price moves are supported by volume participation
    ret = close.pct_change()
    flow = CORR(ret, vol, 30)
    
    # 3. Microstructure volatility: Parkinson range for dispersion
    # Normalized to scale signal against idiosyncratic noise
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # 4. Integrate flow and gap with non-linear weighting (SIGNEDPOWER)
    # Focuses on high-conviction liquidity events while scaling by volatility
    raw_signal = (SIGNEDPOWER(flow, 2) + gap) / (vol_parkinson + 1e-6)
    
    # 5. Dynamic smoothing via DECAYLINEAR (30-bar window)
    # Replaces over-smoothed dual-EMA to increase responsiveness and RankICIR
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # FINAL: Cross-sectional stabilization for beta-neutral projection
    # ZSCORE ensures stable ranking distribution for the B2 book
    return ZSCORE(RANK(smoothed))