from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; use adj_close for momentum and high/low for vol
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate return momentum: 20-day trend as per established lineage success
    momentum = c - c.shift(20)
    
    # Parkinson range volatility: (ln(H/L))^2 to capture intraday dispersion
    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    
    # Liquidity-adjusted momentum: uses turnover as a robustness proxy
    avg_turnover = TS_MEAN(turnover_ratio, 20)
    liquidity_signal = momentum / (avg_turnover + 1e-9)
    
    # Risk-adjust by Parkinson volatility instead of simple return standard deviation
    # This provides a more structural view of regimes compared to historical returns
    scaled_signal = liquidity_signal / (parkinson + 1e-9)
    
    # Smooth the signal using a 24-bar DECAYLINEAR to lower turnover and churn
    # Balancing the responsiveness of the momentum with the cost of execution
    smoothed_signal = DECAYLINEAR(scaled_signal, 24)
    
    # Neutralize the signal against market returns using a rolling regression
    # Captures idiosyncratic alpha by removing systemic beta exposure
    beta = REGBETA(smoothed_signal, mkt, 60)
    neutral_signal = smoothed_signal - (beta * mkt)
    
    # Return the Z-scored signal for consistent cross-sectional ranking
    return ZSCORE(neutral_signal)