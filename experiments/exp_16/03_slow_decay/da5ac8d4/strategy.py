from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for wide-format manipulation
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Estimate idiosyncratic return using a 63-bar window
    # This isolates firm-specific moves while neutralizing market-wide beta sensitivity
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Calculate Amihud-style illiquidity impact: absolute return per ruble value
    # This identifies trading conviction where volume leads to significant price movement
    # Adding 1e-12 ensures numeric stability against zero division in turnover
    amihud = np.abs(resid_ret) / (value + 1e-12)
    
    # 3. Smooth the liquidity impact metric over 126 bars
    # A longer lookback provides a stable foundation for the liquidity-normalization
    # suppressing transient turnover spikes while maintaining cross-sectional health
    avg_amihud = EMA(amihud, 126)
    
    # 4. Construct conviction signal: ratio of idiosyncratic return to liquidity impact
    # Stocks with high resid_ret relative to their average impact are prioritized
    # The signal naturally penalizes illiquid assets that don't demonstrate momentum
    conviction_signal = resid_ret / (avg_amihud + 1e-12)
    
    # 5. Smooth the final raw conviction factor
    # Using a 63-bar EMA to ensure the signal remains responsive to recent regime changes
    # while fulfilling the slow, stable ranking requirement for the long-short book
    smoothed_signal = EMA(conviction_signal, 63)
    
    # 6. Final normalization for the cross-sectional ranking harness
    # ZSCORE transforms the factor into a standard distribution per bar, 
    # allowing the top-K harness to select the most consistent performers
    return ZSCORE(smoothed_signal)