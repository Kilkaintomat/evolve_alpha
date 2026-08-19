from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core panel columns into wide format
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Estimate rolling beta to isolate idiosyncratic return components
    # This removes market-wide momentum bias
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Amihud-style liquidity measure: |ret| / dollar volume
    # Smoothed over 60 bars to capture structural liquidity
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(60).mean()
    
    # Liquidity-adjusted residual momentum
    # We use inverse Amihud to weight the signal towards more liquid, well-behaved names
    # and filter by residual return strength
    signal = resi_ret / (amihud + 1e-9)
    
    # Apply decay-weighted smoothing to stabilize the ranking and reduce turnover
    # This addresses the high signal_turnover_ann observed in parents
    smoothed_alpha = DECAYLINEAR(signal, 40)
    
    # Return cross-sectional ZSCORE to ensure continuous, stable ranking
    # This avoids binary thresholding and promotes granular tail selection
    return ZSCORE(smoothed_alpha)