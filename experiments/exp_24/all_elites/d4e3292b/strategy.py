from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    shares = panel['value'].unstack('secid') / c
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP divergence signal for price discovery pressure
    # Measures how far price has deviated from the volume-weighted average today
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight discovery gap behavior
    # Captures the market's reaction to overnight news versus the previous close
    overnight_gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    
    # 3. Liquidity/Turnover conditioning
    # Use daily turnover ratio to weight the stability of the price signals
    turnover_ratio = v / (shares + 1e-9)
    
    # 4. Aggregation of microstructure mechanisms
    # Normalize signals cross-sectionally to ensure equal contribution to the rank
    # We combine pressure and gap signals, conditioned by turnover intensity
    raw_signal = (ZSCORE(price_pressure) + ZSCORE(overnight_gap)) * ZSCORE(turnover_ratio)
    
    # 5. Simple moving average for light noise reduction
    # A 5-bar window balances responsiveness (recovering IC decay) with turnover costs
    smoothed_signal = TS_MEAN(raw_signal, 5)
    
    # 6. Final cross-sectional ranking
    # Returns the rank-ordered signal frame as required by the harness
    return RANK(smoothed_signal)