from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for microstructure and market-neutral analysis
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate beta to market for residualization
    # Using a 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    beta_lagged = beta.shift(1)
    
    # Residual return: captures idiosyncratic performance signal
    resid_ret = ret - beta_lagged * mkt
    
    # Microstructure pressure: Close-to-VWAP divergence captures short-term price pressure
    # Divergence from VWAP is an informative proxy for institutional flow imbalances
    divergence = (c - v) / v
    
    # Combine idiosyncratic return momentum with microstructure pressure
    # Adding residual return improves alignment with the target metric
    raw_signal = divergence + resid_ret
    
    # Cross-sectional scaling to normalize the impact of different price levels
    scaled_signal = ZSCORE(raw_signal)
    
    # EMA smoothing on the factor to reduce turnover, addressing high churn issues
    # A 5-day EMA provides a balance between reactivity and stability
    smoothed_factor = EMA(scaled_signal, 5)
    
    # Final cross-sectional ranking
    return RANK(smoothed_factor)