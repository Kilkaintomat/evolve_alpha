from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 90-bar lookback.
    # Residuals isolate firm-specific momentum from market-wide moves.
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud-style liquidity impact: absolute daily return scaled by value.
    # This identifies stocks where trading volume corresponds to high price sensitivity.
    amihud = np.abs(resid_ret) / (val + 1e-12)
    avg_amihud = EMA(amihud, 120)
    
    # 3. Factor intensity: residual return adjusted by inverse liquidity impact.
    # Penalizes illiquid names susceptible to manipulation or high cost.
    raw_signal = resid_ret / (avg_amihud + 1e-12)
    
    # 4. Path quality filter: R-squared of the residual return path.
    # Filters for stocks exhibiting stable, consistent trends rather than erratic jumps.
    quality = RSQUARE_T(resid_ret, 60)
    factor_with_quality = raw_signal * quality
    
    # 5. Smoothing with a 180-bar EMA to ensure long-term persistence.
    # This significantly reduces signal turnover to meet the 1-swap/day efficiency goal.
    smoothed_signal = EMA(factor_with_quality, 180)
    
    # 6. Final normalization for the ranking harness.
    # ZSCORE transforms the wide matrix into a standard-normal scale per bar.
    return ZSCORE(smoothed_signal)