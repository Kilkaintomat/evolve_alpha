from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta using a 126-bar window to ensure consistency with block metrics
    # REGBETA calculates slope; we shift by 1 to avoid look-ahead bias
    beta = REGBETA(ret, mkt, 126).shift(1)
    
    # Compute residual return: removing market beta exposure makes the factor beta-neutral
    residual_return = ret - beta * mkt
    
    # VWAP pressure: measures if price has deviated from its volume-weighted average
    # This captures microstructure inefficiencies without relying on noisy rolling correlations
    vwap_pressure = (c / vwap) - 1.0
    
    # Use decaylinear to smooth inputs, lowering turnover and improving rank stability
    # The combination of momentum (residual_return) and mean-reversion (vwap_pressure) provides diversity
    smoothed_res = DECAYLINEAR(residual_return, 60)
    smoothed_vwap = DECAYLINEAR(vwap_pressure, 60)
    
    # Form the factor as a combination of residual momentum and VWAP-based mean reversion
    # RANK ensures cross-sectional consistency and robustness to outliers
    factor = RANK(smoothed_res) - RANK(smoothed_vwap)
    
    return factor