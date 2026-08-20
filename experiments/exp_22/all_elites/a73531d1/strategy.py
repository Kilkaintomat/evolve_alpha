from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack for cross-sectional calculation
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Calculate beta-residual returns (Market Neutrality)
    # Beta is estimated over 252 days, shift 1 to prevent look-ahead
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate Amihud Liquidity: absolute return divided by dollar volume
    # Higher values indicate lower liquidity/higher price impact
    # We use a 60-bar median to smooth out transitory liquidity shocks
    dollar_volume = volume * close
    illiquidity = (res_ret.abs() / (dollar_volume + 1e-6)).rolling(60).median()
    
    # Create a momentum component based on long-term trend (60-day EMA)
    # This captures slow diffusion of information
    trend = EMA(res_ret, 60)
    
    # Combine the signals: liquidity anomaly (as a risk factor) and momentum trend
    # We subtract illiquidity to favor higher liquidity names in the long-only book
    factor = trend - (0.5 * ZSCORE(illiquidity))
    
    # Final smoothing to ensure signal stability and lower turnover
    return EMA(factor, 20)