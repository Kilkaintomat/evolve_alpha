from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_MEAN, DECAYLINEAR, ZSCORE
from seed_pools.ops import RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant series for cross-sectional processing
    close = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-residualize returns: focus on idiosyncratic trend quality
    # Beta estimation window 60 to suit the longer-term trend signal
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 60)
    resid_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Convert residual returns to a cumulative residual price path
    # R-squared is calculated on this idiosyncratic path
    cum_resid = (1 + resid_ret).cumprod()
    
    # 2. Calculate trend quality over a 60-bar window
    # Longer window reduces sensitivity to high-frequency noise
    raw_trend = RSQUARE_T(cum_resid, 60)
    
    # 3. Volume-price interaction: scale trend by relative volume
    # This captures conviction-backed movements rather than volatility noise
    rel_vol = vol / TS_MEAN(vol, 20)
    factor = raw_trend * rel_vol
    
    # 4. Final smoothing to stabilize rankings and reduce turnover
    # DECAYLINEAR ensures the ranking stays persistent over time
    smoothed_factor = DECAYLINEAR(factor, 60)
    
    # Return the wide factor matrix
    return smoothed_factor