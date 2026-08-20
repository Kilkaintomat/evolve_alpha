from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Isolate idiosyncratic alpha using 250-bar rolling beta
    beta = REGBETA(ret, mkt, 250)
    resid_ret = ret - beta.shift(1) * mkt
    
    # 2. Amihud illiquidity proxy: absolute return relative to volume
    # Higher values imply higher price impact per unit of liquidity
    amihud = (resid_ret.abs() / (val + 1e-8)).rolling(30).mean()
    
    # 3. Volume-Price divergence: interaction between residual returns and volume flow
    # Divergence between price momentum and volume can indicate exhaustion
    vp_div = resid_ret * (val / val.rolling(20).mean())
    
    # 4. Integrate microstructure with Amihud weighting to favor illiquid names with clear trends
    signal = vp_div / (amihud + 1e-8)
    
    # 5. Non-linear amplification to boost signals in the tails
    scaled_signal = SIGNEDPOWER(signal, 1.5)
    
    # 6. Smooth aggressively over 200 days to prioritize structural persistence 
    # and minimize turnover regularizer penalty 
    smoothed = DECAYLINEAR(scaled_signal, 200)
    
    # 7. Final cross-sectional ranking
    return RANK(smoothed)