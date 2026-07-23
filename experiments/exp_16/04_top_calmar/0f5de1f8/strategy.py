from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to obtain wide format (begin x secid) for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate residual returns (beta-neutral) using a 63-bar window to isolate idiosyncratic performance.
    # Using beta.shift(1) ensures no look-ahead bias.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate liquidity surge using relative turnover ratio: daily turnover / 90-bar EMA.
    # Normalizing by turnover instead of raw volume accounts for company size effects.
    t_ema = EMA(turnover, 90)
    liq_surge = turnover / (t_ema + 1e-12)
    
    # Combine idiosyncratic return with liquidity signals into a single factor.
    # Product-based interaction favors names with both strong idiosyncratic trends and liquidity conviction.
    raw_factor = resid_ret * liq_surge
    
    # Use a 90-bar EMA to smooth the factor trajectory, significantly reducing signal turnover.
    # This matches the target turnover profile and improves rank consistency over the harness duration.
    smoothed_factor = EMA(raw_factor, 90)
    
    # Impute NaNs cross-sectionally using the mean to maintain full universe coverage for the strategy.
    cs_mean = smoothed_factor.mean(axis=1)
    smoothed_factor = smoothed_factor.apply(lambda row: row.fillna(cs_mean), axis=0)
    
    # Apply ZSCORE for proper cross-sectional ranking before returning to the harness.
    return ZSCORE(smoothed_factor)