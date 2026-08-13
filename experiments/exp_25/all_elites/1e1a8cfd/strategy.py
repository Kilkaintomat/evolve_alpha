from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Amihud liquidity measure: capture microstructure friction (illiquidity)
    # Lower liquidity typically implies higher price impact and potential mean reversion.
    amihud = (ret.abs() / (vol * c)).rolling(60).mean()
    
    # Overnight gap signal: captures information gap between previous close and open
    # Using log-gap for stationarity and scale-invariance.
    gap = np.log(o / (c_prev + 1e-9))
    
    # Interaction: Liquidity-weighted gap
    # High-liquidity gaps are often noise; illiquidity-weighted gaps capture structural drift.
    raw_signal = gap * amihud
    
    # Neutralize beta: isolate idiosyncratic residual return to reduce style correlation.
    # Using a 250-day window for stability in the beta estimate.
    beta = REGBETA(raw_signal, mkt_ret, 250)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret
    
    # Smoothing: 30-day DECAYLINEAR to balance turnover and signal persistence.
    # This mitigates the turnover penalty while maintaining information decay.
    smoothed_alpha = DECAYLINEAR(residual_signal, 30)
    
    # Return the ranked cross-sectional factor for the long-only harness.
    return RANK(smoothed_alpha)