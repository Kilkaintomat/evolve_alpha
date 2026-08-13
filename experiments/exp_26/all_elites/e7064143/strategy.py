from __future__ import annotations
import pandas as pd
from helper import EMA, CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack main features: adj_close for returns, mkt_ret for beta, usdrub for macro context
    adj = panel['adj_close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate daily returns
    ret = adj / adj.shift(1) - 1.0
    
    # Estimate rolling beta to the market (252 bars)
    beta = REGBETA(ret, mkt, 252)
    
    # Calculate idiosyncratic returns: residual = ret - beta * mkt_ret
    resid = ret - beta * mkt
    
    # Calculate macro sensitivity: correlation of residential returns to FX trend (60-day window)
    # This captures how stocks react to RUB depreciation/appreciation
    fx_trend = fx / fx.shift(20) - 1.0
    macro_alpha = CORR(resid, fx_trend, 60)
    
    # Apply EMA smoothing to the signal to ensure stability (reduce churn) and increase persistence
    # This addresses the high turnover regularizer penalty seen in previous iterations
    smoothed_alpha = EMA(macro_alpha, 20)
    
    # Return the scaled factor which will be cross-sectionally ranked in the engine
    return smoothed_alpha