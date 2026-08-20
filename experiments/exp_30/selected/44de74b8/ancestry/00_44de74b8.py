from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic momentum/reversion)
    # Trailing 250 bars is standard for beta stability
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud liquidity measure: absolute return / ruble value
    # Using 60-bar median to filter out noisy spikes and ensure signal stability
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Mean-reversion signal: negative EMA to exploit idiosyncratic reversal
    # 10-bar EMA provides faster responsiveness than the previous 40-bar DECAYLINEAR
    mean_rev = -EMA(res_ret, 10) * liquidity_scaler
    
    # Return ZSCORE to ensure consistent, cross-sectional ranking
    # This forces names into a stable distribution regardless of raw factor magnitude
    return ZSCORE(mean_rev)