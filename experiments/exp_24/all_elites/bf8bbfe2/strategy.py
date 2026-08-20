from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Compute Beta-Residual Returns
    # Estimate rolling beta over 250 bars to isolate idiosyncratic performance
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta * mkt
    
    # 2. Construct Liquidity Anomaly
    # Calculate abnormal turnover: current turnover relative to its trailing mean
    # This captures microstructure frictions rather than raw momentum
    avg_turnover = TS_MEAN(turnover, 20)
    abnormal_turnover = turnover / (avg_turnover + 1e-9)
    
    # 3. Combine Signals
    # Combine the residual return with the liquidity anomaly signal
    # Use EMA for smoothing to reduce turnover and increase signal decay horizon
    raw_alpha = resid_ret * abnormal_turnover
    final_alpha = EMA(raw_alpha, 10)
    
    return final_alpha