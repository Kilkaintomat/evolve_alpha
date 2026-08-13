from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and returns into wide format for efficiency
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate liquidity-adjusted momentum using turnover (volume/shares) for scale-invariance
    # This avoids the large-cap bias of raw volume and improves cross-sectional robustness
    momentum = c - c.shift(12)
    avg_turnover = TS_MEAN(v, 12)
    liquidity_signal = momentum / (avg_turnover + 1e-9)
    
    # Integrate Parkinson volatility measure to dampen signal during high-dispersion periods
    # This captures intra-day range dynamics that simple TS_STD ignores
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(12).mean()
    vol_adjusted_signal = liquidity_signal / (parkinson + 1e-9)
    
    # Add a short-term reversal component (-1*ret) to balance the 12-bar trend-following signal
    # This reduces style overlap and adds a negative-feedback mechanism
    reversal_signal = -1.0 * ret.shift(1)
    
    # Combine signals and smooth using a 12-day linear decay window
    # This reduces signal churn (autocorrelation) and stabilizes the factor path
    combined_signal = vol_adjusted_signal + (reversal_signal * 0.5)
    smoothed_signal = DECAYLINEAR(combined_signal, 12)
    
    # Normalize cross-sectionally to ensure consistent rankings
    return ZSCORE(smoothed_signal)