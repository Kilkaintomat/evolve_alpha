from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and market return for residualization
    adj_c = panel["adj_close"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Calculate beta to IMOEX over a 63-bar window
    beta = REGBETA(ret, mkt_ret, 63)
    # Compute residual returns to remove market exposure
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Compute cumulative residual returns to form a 'residual price path'
    # This allows us to measure trend quality of the idiosyncratic component
    cum_resid = resid_ret.cumsum()
    
    # Calculate the log of the price path to linearize exponential trends
    log_price = np.log(cum_resid.clip(lower=1e-6))
    
    # Use a rolling 63-bar window to compute trend quality (simple correlation/slope proxy)
    # This effectively measures the R^2 or consistency of the trend path
    # We use a 63-day window which is a standard 'slow' lookback for trend
    trend_quality = (log_price - EMA(log_price, 63)) / (ret.rolling(63).std() + 1e-12)
    
    # Apply a final smoothing pass to ensure rank stability
    # This helps in achieving the desired rank autocorrelation of > 0.9
    return EMA(trend_quality, 21)