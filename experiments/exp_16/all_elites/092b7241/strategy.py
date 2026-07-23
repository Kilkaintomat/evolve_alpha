from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide (begin x secid) frame for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Residualize returns using 63-bar beta to isolate idiosyncratic performance,
    # avoiding market-wide momentum capture which causes style correlation.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Use price-volume interplay to define an anomaly: idiosyncratic returns
    # interacting with log-volume as a proxy for liquidity-driven trend sustainability.
    # Interaction over 63 bars balances responsiveness and signal smoothness.
    factor = TS_CORR(resid_ret, LOG(vol + 1e-12), 63)
    
    # Smoothing the signal with a 63-bar EMA to ensure rank stability
    # and reduce turnover, pushing signal_turnover_ann toward the target < 10.
    smooth_factor = EMA(factor, 63)
    
    # Returning the wide factor matrix for cross-sectional ranking.
    return smooth_factor