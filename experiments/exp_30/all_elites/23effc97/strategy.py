from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic return)
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud liquidity measure: absolute return / ruble value
    # Using 60-bar median to ensure stability as per insights
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).median()
    liquidity_scaler = 1.0 / (amihud + 1e-9)
    
    # Price-Volume interaction term to differentiate from momentum
    pv_corr = CORR(ret, vol, 20)
    
    # Parkinson Volatility to normalize momentum intensity
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
    
    # Alpha construction: Combine negative idiosyncratic EMA (mean reversion) 
    # with price-volume interaction, scaled by liquidity and volatility
    raw_alpha = -EMA(res_ret, 10) + 0.5 * pv_corr
    conditioned_alpha = raw_alpha * vol_scaler * liquidity_scaler
    
    # Smoothed signal using DECAYLINEAR(20) for responsiveness and persistence
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 20)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)