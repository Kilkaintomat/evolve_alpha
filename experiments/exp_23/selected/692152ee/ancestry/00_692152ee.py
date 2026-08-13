from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    close = panel['close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate Parkinson Range Volatility (high/low) to measure intraday price dispersion
    # Using parkinson range as a proxy for volatility normalization
    parkinson_vol = (high / low).apply(lambda x: x.rolling(window=20).mean())
    
    # Calculate the raw low-to-close ratio which typically acts as a reversal signal
    raw_signal = low / (close + 1e-12)
    
    # Calculate rolling beta relative to IMOEX to residualize the signal
    # Beta estimated on a standard 252-day window as per task constraints
    beta = REGBETA(raw_signal, mkt_ret, 252)
    
    # Subtract beta-induced component to obtain the idiosyncratic (residual) alpha
    # This forces the signal to capture stock-specific microstructure anomalies
    residual_alpha = raw_signal - (beta * mkt_ret)
    
    # Adjust for intraday volatility by scaling the residual signal
    # This helps in prioritizing stable trends over high-noise price spikes
    vol_adjusted_signal = residual_alpha / (parkinson_vol + 1e-12)
    
    # Apply DECAYLINEAR smoothing with a 60-day window to reduce signal churn
    # This helps maintain a low signal turnover, as 269.6 was identified as a penalty driver
    smoothed_alpha = DECAYLINEAR(vol_adjusted_signal, 60)
    
    # Return the cross-sectional ranking on each bar
    return RANK(smoothed_alpha)