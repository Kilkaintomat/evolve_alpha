from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid') + 1e-6

    # 1. Amihud Liquidity Ratio
    # Measures price impact per unit of volume; higher indicates lower liquidity/higher cost
    amihud = np.abs(ret) / value
    amihud_30 = amihud.rolling(30).mean()
    
    # 2. Overnight Gap Alpha
    # Captures opening rebalancing dynamics; normalized by 20d std to filter noise
    gap = (open_p / close.shift(1)) - 1
    gap_signal = gap / (gap.rolling(20).std() + 1e-9)

    # 3. Institutional Flow Interaction
    # Flow is return-volume correlation; we multiply by amihud to weight by liquidity risk
    flow = CORR(ret, vol, 20)
    raw_signal = flow * amihud_30 * gap_signal
    
    # 4. Temporal Decay: Reduced to 25 bars to balance stability and responsiveness
    # This reduces signal churn (improving regularizer) while maintaining predictive edge
    smoothed = DECAYLINEAR(raw_signal, 25)
    
    # Final cross-sectional ranking provides robust inputs for beta-neutral projection
    return ZSCORE(RANK(smoothed))