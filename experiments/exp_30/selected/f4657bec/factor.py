from __future__ import annotations
import pandas as pd
from helper import REGBETA, ZSCORE, SHIFT, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate Parkinson volatility to filter for stable price action
    # High volatility suggests regime instability; we dampen signals accordingly
    parkinson_vol = (hi / (lo + 1e-9)).rolling(60).mean()
    vol_scaler = 1.0 / (parkinson_vol + 1e-3)

    # Use a decay-weighted beta for better adaptation to regime shifts
    # This provides a more robust estimate of idiosyncratic return than a simple 60-bar window
    beta = REGBETA(ret, mkt, 120)
    resi_ret = ret - beta.shift(1) * mkt

    # Use rank-transformed idiosyncratic return to enforce distribution consistency
    # This prevents extreme returns from dominating the cross-sectional ranking
    alpha_raw = RANK(resi_ret) * vol_scaler

    # Apply a 120-bar DECAYLINEAR to enforce long-term persistence and reduce signal churn
    # The previous 40-bar EMA was too short, leading to excessive turnover costs
    smoothed_signal = DECAYLINEAR(alpha_raw, 120)

    # Final cross-sectional ZSCORE ensures neutrality and stable book exposure
    return ZSCORE(smoothed_signal)