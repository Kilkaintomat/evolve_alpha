from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, TS_RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives with alignment for cross-sectional operations
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Institutional Flow Proxy: 30-day return-turnover correlation
    # Captures persistent movement signatures to identify accumulation/distribution
    flow = RANK(CORR(ret, val, 30))
    
    # 2. Mean Reversion: 20-day return reversal
    # Extended window to 20 bars to match information decay, reducing excessive churn
    mean_reversion = -1 * RANK(TS_RANK(ret, 20))
    
    # 3. Liquidity/Volume Quality: Relative turnover stability
    # Using rank-based relative volume to gate signal conviction
    turnover = panel['turnover'].unstack('secid')
    liq_gate = RANK(turnover.rolling(60).median())
    
    # 4. Additive Composite: Combines institutional flow and mean-reversion
    # Additive structure prevents component cancellation common in multiplicative models
    raw_signal = (flow + mean_reversion) * liq_gate
    
    # 5. Temporal Smoothing: 20-bar decay
    # Balances responsiveness against the need for lower rank turnover
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Final ranking for beta-neutral projection stability
    return RANK(smoothed)