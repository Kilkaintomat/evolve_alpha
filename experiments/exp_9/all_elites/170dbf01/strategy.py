from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, TS_SUM, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Residual momentum component
    ret = panel["ret"].unstack("secid")  # Daily total returns for each security
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # Daily IMOEX return (same for all securities on a given day)
    beta = REGBETA(ret, mkt, 250)  # Rolling annual beta of each security to the market
    # Residual: return minus yesterday's beta multiplied by market return
    resid = ret.sub(beta.shift(1).mul(mkt, axis=0))  
    # Momentum: sum of residuals over a year minus the last month (12-1 pattern)
    mom_resid = TS_SUM(resid, 252) - TS_SUM(resid, 21) 
    # Cross-sectional rank of residual momentum
    ranked_mom_resid = RANK(mom_resid)

    # Price vs. Moving Average component
    px = panel["adj_close"].unstack("secid") # Adjusted close prices (dates x securities)
    # Deviation of price from its 50-day moving average
    gap = px / TS_MEAN(px, 50) - 1.0
    # Cross-sectional rank of the price-MA gap
    ranked_gap = RANK(gap)

    # Combine the two ranked factors
    # Summing ranks is a simple way to combine independent signals
    combined_factor = ranked_mom_resid + ranked_gap
    
    return combined_factor