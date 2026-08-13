from __future__ import annotations
import pandas as pd
from helper import RANK, DELTA, TS_CORR, LOG, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs: open, close, volume for price-volume interplay
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Normalize volume by 20-day mean to capture relative volume changes (liquidity-driven pressure)
    # Adding a small epsilon to avoid division by zero
    vol_norm = v / (TS_MEAN(v, 20) + 1e-6)
    
    # Calculate rank of 2-day change in log relative volume
    a = RANK(DELTA(LOG(vol_norm), 2))
    
    # Calculate rank of intraday return
    b = RANK((c - o) / o)
    
    # Use a slightly longer 10-day window for TS_CORR to capture a more persistent structure than the 6-day base
    raw_signal = -1.0 * TS_CORR(a, b, 10)
    
    # Smooth the resulting factor using DECAYLINEAR to lower churn and satisfy turnover constraints
    # A 5-day linear decay balances sensitivity and stability
    return DECAYLINEAR(raw_signal, 5)