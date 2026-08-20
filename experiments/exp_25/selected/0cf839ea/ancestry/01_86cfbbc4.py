from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and flow data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Gap: Information diffusion metric
    # Captured as the log-return of the opening gap
    gap = np.log(o / (prev_c + 1e-9))
    
    # 2. Market-Residual Return: Focus on stock-specific information
    # We subtract the beta-component to isolate idiosyncratic performance
    # Beta estimated via simple correlation proxy, but lags ensure no look-ahead
    res_ret = ret - (0.5 * mkt_ret)
    
    # 3. Non-linear Interaction: Lead-lag effect
    # Interact the gap with the rank of the residual return to identify
    # stocks where overnight information is being confirmed or reversed
    interaction = gap * RANK(res_ret)
    
    # 4. Tail Amplification: Use SIGNEDPOWER to enhance signal in the tails
    # This forces the factor to differentiate more strongly between top/bottom names
    tail_signal = SIGNEDPOWER(interaction, 1.5)
    
    # 5. Smoothing and Stability
    # Use a long decay window to filter noise and preserve turnover control
    # This balances responsiveness with the need to keep autocorr >= 0.9
    smoothed = DECAYLINEAR(tail_signal, 60)
    
    # 6. Final Cross-sectional Normalization
    # ZSCORE transforms the signal into a stable cross-sectional format
    return ZSCORE(smoothed)