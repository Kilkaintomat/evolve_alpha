from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, DECAYLINEAR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; use 90-bar windows for stability
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Idiosyncratic return: residualize vs IMOEX to isolate company-specific alpha
    # Using 90 days to capture slow-moving structural trends
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Liquidity pressure: LOG of volume relative to its 90-day EMA
    # Dampens outliers to prioritize consistent trend-following behavior
    vol_ma = EMA(vol, 90)
    liq_pressure = np.log((vol / (vol_ma + 1e-12)) + 1.0)
    
    # Signal construction: product of idiosyncratic return and liquidity pressure
    # Ensures only trends supported by volume are prioritized
    raw_signal = resid_ret * liq_pressure
    
    # Volatility normalization: divide by local std to handle regime-dependent noise
    # Prevents high-vol names from dominating the rank
    vol_norm = raw_signal / (TS_STD(raw_signal, 90) + 1e-12)
    
    # Final smooth: DECAYLINEAR(252) forces high persistence and low turnover
    # consistent with surviving and low turnover signals in the archive
    smoothed_signal = DECAYLINEAR(vol_norm, 252)
    
    # Rank normalization ensures uniform cross-sectional signal distribution
    return RANK(smoothed_signal)