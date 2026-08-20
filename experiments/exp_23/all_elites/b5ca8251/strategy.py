from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Overnight Gap: Capture information diffusion from previous close to today open
    gap = (open_p / close.shift(1)) - 1.0
    
    # 2. VWAP-Close Divergence: Microstructure liquidity pressure
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 3. Relative Volume: Identify high-conviction institutional order flow
    # Use 20-day median turnover to normalize today's volume activity
    med_turnover = turnover.rolling(20).median()
    rel_vol = turnover / (med_turnover + 1e-9)
    
    # 4. Parkinson Volatility: Robust range-based volatility proxy
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 5. Synthesize factors into a single adaptive alpha
    # Weigh gap and divergence by relative volume to capture liquidity-validated moves
    # Parkinson proxy scales the signal against volatility-risk
    weighted_signal = (gap - 0.5 * vwap_divergence) * RANK(rel_vol)
    raw_signal = weighted_signal / (np.sqrt(vol_proxy) + 1e-9)
    
    # 6. Faster decay windows to reduce autocorrelation and improve signal recency
    # 10 bars chosen to capture short-term microstructure alpha decay
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # Final cross-sectional normalization to ensure stable cross-sectional ranking
    return ZSCORE(smoothed_signal)