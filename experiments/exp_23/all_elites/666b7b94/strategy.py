from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adj_close for returns and volume for liquidity weighting
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate volume-weighted price trend to differentiate from pure price momentum
    # This captures liquidity-informed price discovery rather than just noise
    price_trend = DECAYLINEAR(c, 22)
    vol_flow = DECAYLINEAR(v, 22)
    v_weighted_momentum = price_trend * (vol_flow / TS_MEAN(vol_flow, 60))
    
    # Generate macro regime tilt using the 10-day trend of USDRUB
    # This forces the factor to adapt its exposure based on currency volatility regimes
    fx_trend = fx / fx.shift(10) - 1
    
    # Combine momentum signal with macro conditioning
    # This mechanism adds an external regime-switching layer to the alpha
    raw_signal = v_weighted_momentum * fx_trend
    
    # Apply cross-sectional ranking and final smoothing to stabilize turnover
    # DECAYLINEAR smoothing reduces the daily rank-churn, addressing the high turnover regularizer
    final_rank = RANK(DECAYLINEAR(raw_signal, 10))
    
    return final_rank