from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close to avoid split/dividend noise
    close = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns and market-neutralize them to capture idiosyncratic trend
    returns = close.pct_change()
    beta = REGBETA(returns, mkt_ret, 90)
    resid = (returns - beta.shift(1) * mkt_ret).fillna(0)
    
    # Calculate a 120-bar trend signal: mean residual return divided by local volatility
    # This creates a Sharpe-like trend quality metric per security
    vol = TS_STD(resid, 120)
    trend_signal = resid.rolling(120).mean() / (vol + 1e-6)
    
    # Smooth the final ranking signal to reduce turnover and increase rank autocorrelation
    # 120-bar EMA provides a balance between responsiveness and structural persistence
    factor = EMA(trend_signal, 120)
    
    # Return the wide factor matrix for cross-sectional ranking
    return factor