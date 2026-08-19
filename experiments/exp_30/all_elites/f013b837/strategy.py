from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for beta-neutral volume-price analysis
    # c: close price, vwap: volume-weighted avg, mkt: market return
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate trailing 250-bar beta for market neutrality as per instructions
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate volume-price deviation: relative distance of Close from VWAP
    # This captures liquidity-induced price pressure (microstructure signal)
    vp_dev = (c - vwap) / (c + 1e-9)
    
    # Smooth the deviation over 60 bars to reduce churn (turnover reduction)
    # and improve persistence of the signal relative to the 1-bar horizon
    smoothed_vp = TS_MEAN(vp_dev, 60)
    
    # Combine the microstructure signal with the beta-neutral residual return
    # The interaction between persistent deviation and residual alpha helps stability
    alpha = smoothed_vp * beta_neutral_ret.rolling(60).mean()
    
    # Return a ranked cross-sectional factor for robust portfolio construction
    # The rank transformation ensures the book remains neutral and constrained
    return RANK(alpha)