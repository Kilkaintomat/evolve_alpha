from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns: using turnover ratio (volume / shares) rather than raw volume
    # to normalize for company size effects, improving cross-sectional comparability.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Residualize returns using 63-bar beta to isolate idiosyncratic performance,
    # ensuring the signal is beta-neutral and less correlated with the market index.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate liquidity intensity: abnormal turnover relative to a 63-bar EMA trend.
    # This captures microstructure surges indicative of conviction-driven moves.
    t_ema = EMA(turnover, 63)
    liquidity_surge = turnover / (t_ema + 1e-12)
    
    # Calculate rolling volatility of residual returns to penalize high-volatility, 
    # low-conviction assets, effectively reducing the Ulcer index.
    rolling_vol = TS_STD(resid_ret, 63)
    
    # Signal construction: intensity-weighted idiosyncratic trends scaled by risk.
    # This interaction prioritizes trends with volume confirmation while dampening noisy assets.
    factor = (resid_ret * liquidity_surge) / (rolling_vol + 1e-12)
    
    # Smooth with a 63-bar EMA to improve stability and keep signal_turnover_ann low,
    # ensuring the strategy stays within the 1-swap-per-day structural constraint.
    return EMA(factor, 63)