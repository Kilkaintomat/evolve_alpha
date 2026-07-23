from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR, SHIFT

# The objective is a slow, smooth, volume-weighted momentum factor.
# This reduces signal churn (improving turnover) and focuses on persistent trends.

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to maintain continuity across corporate actions.
    close = panel['adj_close'].unstack('secid')
    # Use volume as a proxy for liquidity-driven conviction.
    volume = panel['volume'].unstack('secid')
    
    # Compute daily log-returns for momentum base.
    # Log-returns are generally more stable for time-series aggregation.
    returns = (close / SHIFT(close, 1)).apply(lambda x: x.apply(lambda val: (val - 1.0)))
    
    # Rank volume cross-sectionally to identify high-liquidity names.
    # Period 63 (approx 3 months) aligns with the 'slow and smooth' requirement.
    vol_rank = TS_RANK(volume, 63)
    
    # Liquidity-weighted momentum signal.
    # High volume rank multiplies high returns to capture high-conviction trends.
    raw_signal = returns * vol_rank
    
    # Use a DECAYLINEAR filter over 63 bars to create a persistent ranking.
    # This matches the successful 'slow and smooth' survivor profiles.
    factor = DECAYLINEAR(raw_signal, 63)
    
    return factor