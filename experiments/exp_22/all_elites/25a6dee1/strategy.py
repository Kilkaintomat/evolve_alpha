from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-9)
    r = panel['ret'].unstack('secid')
    
    # 1. Price trend quality via RSQUARE_T (30d window)
    linearity = RSQUARE_T(c, 30)
    
    # 2. Amihud Liquidity Measure (10d avg of |ret| / value)
    # Lower value implies higher liquidity/less friction
    amihud = TS_MEAN(abs(r) / v, 10)
    liq_weight = RANK(-amihud)  # High rank = High liquidity
    
    # 3. Trend signal: Linearity gated by liquidity
    # Use SIGNEDPOWER to prevent extreme linearity values from dominating
    raw_signal = SIGNEDPOWER(linearity, 0.5) * liq_weight
    
    # 4. Reversal refresh: Extend window to 21d to reduce turnover
    # Apply non-linear damping to the reversal component
    rev = RANK(r.rolling(21).sum())
    
    # 5. Composite: Balance trend following with regime-appropriate reversal
    # The reversal component refresh targets signal staleness
    final_signal = RANK(raw_signal) - 0.3 * SIGNEDPOWER(rev, 1.5)
    
    # Return final ranking: wide matrix, daily bars
    return RANK(final_signal)