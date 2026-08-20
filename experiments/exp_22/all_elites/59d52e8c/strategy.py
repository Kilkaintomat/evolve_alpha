from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for returns and mkt_ret for market neutralization
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate beta-residual momentum over a 60-day window
    # This isolates stock-specific momentum from market beta
    beta = REGBETA(ret, mkt_ret, 60)
    res = ret - beta * mkt_ret
    mom = EMA(res, 60)
    
    # Normalize by turnover ratio to favor liquid, stable momentum trends
    # This scales out idiosyncratic volatility spikes
    turnover = panel['turnover'].unstack('secid')
    vol_avg = EMA(turnover, 60).replace(0.0, np.nan)
    liq_adj_mom = mom / vol_avg
    
    # Apply cross-sectional rank normalization per bar for stability
    rank_mom = RANK(liq_adj_mom)
    
    # Use DECAYLINEAR to smooth the factor over 40 days
    # This addresses the high turnover and autocorrelation observed in the parent
    final_factor = DECAYLINEAR(rank_mom, 40)
    
    return final_factor