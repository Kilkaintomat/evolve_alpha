from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create (begin x secid) structure
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Beta-neutralization using 63-bar window to isolate idiosyncratic performance
    # This stabilizes the signal by removing market-wide beta sensitivity
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Use RANK(turnover) to normalize liquidity intensity across names
    # Ranking ensures that extreme turnover outliers do not disproportionately influence the factor
    liquidity_intensity = RANK(turnover)
    
    # Interaction between idiosyncratic return and rank-standardized liquidity
    # Only trends accompanied by significant relative turnover contribute to the signal
    factor = resid_ret * liquidity_intensity
    
    # Apply DECAYLINEAR smoothing (60 days) to enforce slow, stable rank transitions
    # This satisfies the fitness requirement for rank autocorrelation >= 0.9 and reduces turnover
    return DECAYLINEAR(factor, 60)