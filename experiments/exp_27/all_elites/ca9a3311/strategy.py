from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Flow Proxy: Correlation between return and volume
    # Indicates institutional participation in trends
    flow = RANK(CORR(ret, vol, 30))
    
    # 2. Overnight Gap: Information from open-to-close jumps
    overnight_gap = RANK(open_p / close.shift(1) - 1)
    
    # 3. Short-term mean reversion: Identify overextension
    # Captured via 5-day rank to isolate stocks that deviate from peers
    reversion = TS_RANK(ret, 5)
    
    # 4. Multiplicative interaction: Focus on flow-alignment
    # Combining flow and gap triggers only when directional sentiment is strong
    # Multiplied by reversion to filter mean-reverting exhaustion states
    raw_signal = (flow * overnight_gap) * (1.0 - reversion)
    
    # 5. Temporal Decay: 20-bar window for increased responsiveness
    # Reduced from 60 to adapt better to microstructure regime changes
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 6. Cross-sectional ranking for beta-neutral book stability
    return RANK(smoothed)