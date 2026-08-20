from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, REGBETA, EMA, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate beta-residual returns (idiosyncratic momentum)
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250)
    res_ret = panel['ret'].unstack('secid') - beta.shift(1) * mkt_ret
    
    # Macro-conditioned regime tilt: trend of USDRUB
    # Using 10-bar trend to condition momentum intensity
    usd_trend = (usdrub / SHIFT(usdrub, 10)) - 1
    
    # Parkinson Volatility to normalize momentum intensity
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
    
    # Momentum: 10-bar idiosyncratic trend, volatility-scaled
    momentum = EMA(res_ret, 10) * vol_scaler
    
    # Overnight gap reversal: microstructure mean-reversion
    overnight_gap = (o / SHIFT(adj_c, 1)) - 1
    
    # Combined signal with dynamic macro-tilt (usd_trend)
    # Momentum is reinforced when USD is trending positively
    raw_alpha = (momentum * (1 + usd_trend)) - overnight_gap
    
    # Smoothed signal using DECAYLINEAR(10) to reduce turnover while remaining agile
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)