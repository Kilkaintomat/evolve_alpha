from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures needed for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate residual returns: R_adj = R - beta * R_mkt. 
    # Using 250-day window for robust beta estimate, lag-1 to prevent lookahead.
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Momentum over 60-day horizon to capture structural trend persistence.
    # Using adjusted close log returns for better additive properties in momentum.
    mom = res_ret.rolling(60).mean()
    
    # Scale by volatility to stabilize the signal and prevent high-volatility names from dominating.
    # This should help improve the Martin ratio by identifying risk-adjusted winners.
    vol_scale = TS_STD(res_ret, 60)
    signal = mom / (vol_scale + 1e-6)
    
    # Smooth with an EMA(90) to ensure low signal turnover and focus on long-term trends.
    # This balances responsiveness with the need to keep turnover regularizer impact low.
    smoothed_signal = EMA(signal, 90)
    
    # Cross-sectional ZSCORE to ensure consistent ranking and neutralize market-wide shifts.
    return ZSCORE(smoothed_signal)