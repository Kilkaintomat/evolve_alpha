from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volumes for cross-sectional processing
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = close.pct_change(fill_method=None)

    # Abnormal volume: current volume relative to 60-bar moving average
    # This captures sudden liquidity shocks that often precede reversals
    sma60_vol = SMA_CN(volume, 60, 1)
    abnormal_volume = volume / sma60_vol

    # Price-volume reversal mechanism:
    # Scale abnormal volume by the negation of the return to capture
    # the tendency for high-turnover days to signal exhaustion or overreaction.
    # Using EMA as a decay-weight buffer to reduce signal churn.
    raw_signal = -ret * abnormal_volume
    
    # Apply EMA decay smoothing to reduce signal noise and rank autocorrelation,
    # which makes the ranking more robust against microstructure noise.
    smoothed_signal = EMA(raw_signal, 10)

    # Return the cross-sectional rank of the signal
    return RANK(smoothed_signal)