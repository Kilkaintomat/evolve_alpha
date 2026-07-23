from __future__ import annotations

import pandas as pd
import numpy as np
from helper import RANK, SIGN, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, range bounds, and turnover
    px_close = panel["adj_close"].unstack("secid")
    px_open = panel["open"].unstack("secid")
    px_high = panel["high"].unstack("secid")
    px_low = panel["low"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 1. Decompose returns into overnight (gap) and intraday segments
    prev_close = SHIFT(px_close, 1)
    gap_ret = (px_open - prev_close) / prev_close.fillna(1.0)
    intra_ret = (px_close - px_open) / px_open.fillna(1.0)
    
    # 2. Compute signed turnover flows for both segments and smooth slow (90-day)
    # Overnight flow represents institutional orders; intraday represents retail liquidity
    signed_gap_flow = SIGN(gap_ret) * turnover.fillna(0.0)
    signed_intra_flow = SIGN(intra_ret) * turnover.fillna(0.0)
    
    # Blend with mild emphasis on the overnight flow dynamics (1.5x)
    blended_flow = (1.5 * signed_gap_flow + signed_intra_flow)
    smooth_flow = TS_MEAN(blended_flow, 90)
    
    # 3. Calculate Parkinson range-based volatility over 90 days
    # Parkinson's formula uses high/low ratios, which are more efficient than close-to-close variance
    log_hl = np.log(px_high / px_low.replace(0.0, np.nan))
    parkinson_var = (log_hl ** 2) / (4.0 * np.log(2.0))
    parkinson_vol = TS_MEAN(parkinson_var, 90) ** 0.5
    
    # 4. Cross-sectional rank normalization to eliminate outliers before division
    # This ensures that extreme volatility or flow values do not disproportionately dominate
    norm_flow = RANK(smooth_flow)
    norm_vol = RANK(parkinson_vol)
    
    # Divide normalized flow by normalized volatility to reward high-consistency, low-volatility trends
    risk_adj_flow = norm_flow / norm_vol.replace(0.0, np.nan).fillna(1.0)
    
    # 5. Apply a slow EMA (21-day) to significantly reduce annual portfolio turnover
    slow_factor = EMA(risk_adj_flow, 21)
    
    return RANK(slow_factor)