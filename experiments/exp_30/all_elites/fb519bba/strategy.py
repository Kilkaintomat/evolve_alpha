from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Capture intraday and overnight reversal components
    # Overnight gap reversal: high overnight gaps often revert in the first bar
    overnight_ret = (open_p / SHIFT(close, 1)) - 1
    # Intraday reversal: open to close movement mean reversion
    intraday_ret = (close / open_p) - 1
    reversal_signal = -(overnight_ret + intraday_ret)
    
    # Volume normalization with capping to prevent outlier spikes
    vol_norm = volume / volume.rolling(60).median()
    vol_norm = vol_norm.clip(0.1, 5.0) # Cap volume factor impact
    
    # Path quality filter: Parkinson volatility scaling
    # Normalizing by vol reduces style correlation and filters noise-driven price moves
    parkinson_vol = LOG(high / (low + 1e-9)) ** 2
    vol_scaler = 1.0 / (parkinson_vol.rolling(60).mean() + 1e-9)
    
    # Combine reversal and filtered volume
    conditioned_signal = reversal_signal * vol_norm * vol_scaler
    
    # Increase decay window to 60 bars to reduce turnover and increase stability
    # This aligns with the execution horizon and lowers the turnover penalty
    smoothed_signal = DECAYLINEAR(conditioned_signal, 60)
    
    # Return ZSCORE to ensure consistent cross-sectional ranking
    return ZSCORE(smoothed_signal)