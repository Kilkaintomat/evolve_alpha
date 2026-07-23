from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for total return and dividend-adjusted trend
    price = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate raw returns
    returns = price.pct_change()
    
    # Residualize returns relative to market return using 90-day window
    # REGBETA(y, x, window) returns the beta coefficient
    beta = REGBETA(returns, mkt_ret, 90)
    resid = returns - beta.shift(1) * mkt_ret
    
    # Create a volume-weighted return signal to emphasize high-liquidity moves
    # Scale returns by abnormal volume (volume relative to 60-day average)
    vol_weight = volume / TS_MEAN(volume, 60)
    weighted_resid = resid * vol_weight
    
    # Apply EMA smoothing over 90 bars to ensure the signal is slow and smooth
    # This reduces signal turnover and increases rank autocorrelation
    factor = EMA(weighted_resid, 90)
    
    # Return the wide factor matrix
    return factor