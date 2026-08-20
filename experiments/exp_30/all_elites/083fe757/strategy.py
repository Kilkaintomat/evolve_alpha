from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic momentum)
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud liquidity measure: absolute return / ruble value
    # Smaller Amihud means more liquid, so we use inverse for scaling
    amihud = (ret.abs() / (val + 1e-9)).rolling(20).mean()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Parkinson Volatility to normalize momentum intensity
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
    
    # Momentum: 20-bar idiosyncratic trend, liquidity and volatility scaled
    momentum = EMA(res_ret, 20) * vol_scaler * liquidity_scaler
    
    # Smoothed signal using DECAYLINEAR(40) to balance turnover and signal persistence
    smoothed_alpha = DECAYLINEAR(momentum, 40)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)