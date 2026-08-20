from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs for return and risk calculation
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Exogenous macro context: oil price
    
    # Estimate beta relative to market for residualization
    # Using a standard 250-bar rolling window to ensure stability
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Calculate beta-neutral residual returns to isolate stock-specific alpha
    # Using a 1-bar lag for beta to prevent look-ahead bias
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # Capture macro-trend interaction: Brent oil price momentum
    # Linking stock residuals to oil macro trends improves regime robustness
    oil_trend = (brent / SHIFT(brent, 20)) - 1.0
    
    # Combine residual returns with oil-trend sensitivity
    # This interaction identifies alpha sensitive to commodity-driven shocks
    composite = residual_ret * oil_trend
    
    # Apply DECAYLINEAR smoothing to the signal to enforce persistence
    # A 126-bar window reduces rank churn, keeping turnover costs low
    smoothed = DECAYLINEAR(composite, 126)
    
    # Rank across cross-section to standardize and stabilize signals
    return RANK(smoothed)