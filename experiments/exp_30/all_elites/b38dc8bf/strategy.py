from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to build microstructure signals
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. VWAP deviation: measure institutional execution pressure
    # This captures the gap between fair value and execution activity
    vwap_dev = (c - v) / (c + 1e-9)
    
    # 2. Parkinson Volatility: robust measure of daily range risk
    # Parkinson range is a more stable volatility proxy than return-based std
    parkinson_vol = LOG(h / (l + 1e-9)).rolling(60).mean()
    
    # 3. Liquidity-weighted Alpha
    # Invert the VWAP deviation to bet against liquidity-taking pressure
    # Normalize by the 60-day volatility regime to dampen signals in noisy periods
    alpha = -1.0 * vwap_dev / (parkinson_vol + 1e-6)
    
    # 4. Persistence Filter
    # DECAYLINEAR(90) forces the signal to capture structural trends rather than noise
    # This significantly reduces turnover relative to the RSI-based parent
    smoothed_alpha = DECAYLINEAR(alpha, 90)
    
    # 5. Cross-sectional ZSCORE to ensure relative ranking and stability
    return ZSCORE(smoothed_alpha)