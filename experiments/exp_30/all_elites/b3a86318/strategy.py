from __future__ import annotations
import pandas as pd
from helper import TS_MIN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Parkinson volatility proxy (high/low range) to normalize signal noise
    # High range means more volatility, which often implies noise in price-level signals
    parkinson_vol = (hi / lo).rolling(60).mean()
    
    # Compute price-level reversal signal using 60-bar MIN
    # 60 bars provides much higher inertia than the original 5 bars
    raw_signal = TS_MIN(lo, 60) / c
    
    # Normalize by Parkinson volatility to ensure signal quality is scaled by market regime
    # This prevents high-volatility noise from dominating the ranking
    scaled_signal = raw_signal / (parkinson_vol + 1e-6)
    
    # Apply DECAYLINEAR to enforce longer-term persistence, reducing turnover significantly
    # 60-bar decay ensures the signal survives the execution lag and reduces churn costs
    smoothed_signal = DECAYLINEAR(scaled_signal, 60)
    
    # Final cross-sectional normalization to stabilize the ranking for the long-only book
    return ZSCORE(smoothed_signal)