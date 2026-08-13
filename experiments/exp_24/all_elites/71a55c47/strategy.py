from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for price-volume interplay study
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # Calculate cross-sectional ranking to standardize inputs
    rank_h = RANK(h)
    rank_v = RANK(v)
    
    # Use 20-day window for correlation to capture structural rather than noise-driven liquidity patterns
    # Using TS_CORR with a 20-bar window provides a more persistent signal than the original 3-bar window
    raw_signal = TS_CORR(rank_h, rank_v, 20)
    
    # Apply ZSCORE to normalize the factor cross-sectionally, reducing sensitivity to outliers
    norm_signal = ZSCORE(raw_signal)
    
    # Apply EMA decay to stabilize the signal and reduce turnover, addressing the high turnover regularizer
    # EMA with span 20 provides meaningful persistence to the signal, reducing the churn of the long-only book
    smoothed_signal = EMA(norm_signal, 20)
    
    # Return the smoothed signal; sign is positive as the raw correlation was found to have a directional bias
    return smoothed_signal