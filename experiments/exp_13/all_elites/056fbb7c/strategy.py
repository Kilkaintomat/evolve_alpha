from __future__ import annotations

import pandas as pd 
import numpy as np

from helper import RANK, SIGN, DELTA, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price and volume metrics from the panel
    px_close = panel["adj_close"].unstack("secid")             # Adjusted close used for returns
    vwap = panel["vwap"].unstack("secid").fillna(px_close)     # Volume Weighted Average Price
    turnover = panel["turnover"].unstack("secid").fillna(0.0)   # Turnover ratio (volume / shares outstanding)
    
    # 2. Compute intraday price pressure (close price relative to vwap)
    # This signals institutional demand pressure towards the end of the session
    px_pressure = (px_close - vwap) / vwap.replace(0.0, np.nan)
    px_pressure = px_pressure.fillna(0.0)
    
    # 3. Accumulate signed turnover flow with a stable 63-bar EMA
    signed_flow = SIGN(px_pressure) * turnover
    stable_flow = EMA(signed_flow, 63)
    
    # Calculate the long-term direction (slope) of volume-signed flow over 63 bars
    flow_slope = DELTA(stable_flow, 63)
    
    # 4. Compute a scale-neutral Amihud illiquidity proxy using daily returns divided by turnover
    # This prevents absolute price levels from biasing the illiquidity metric
    prev_close = SHIFT(px_close, 1)
    abs_ret = (px_close - prev_close).abs() / prev_close.fillna(1.0)
    amihud = TS_MEAN(abs_ret / turnover.replace(0.0, np.nan), 63).fillna(0.0)
    
    # 5. Apply sign-conditioned interaction instead of symmetric multiplication
    # Illiquidity amplifies BOTH upward momentum (inflows) and downward panic (outflows)
    rank_slope = RANK(flow_slope)
    rank_amihud = RANK(amihud)
    
    # Center the flow slope rank around 0 to get signed momentum direction
    signed_momentum = (rank_slope - 0.5) * 2.0
    
    # Interaction: scale the direction of flow by the intensity of illiquidity
    raw_factor = signed_momentum * rank_amihud
    
    # 6. Smooth the interaction factor with a slow 40-day EMA to minimize turnover
    smooth_factor = EMA(raw_factor, 40)
    
    # Return the clean cross-sectional rankings
    return RANK(smooth_factor)