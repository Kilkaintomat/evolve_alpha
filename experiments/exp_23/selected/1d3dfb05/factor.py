from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals for directional count
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate directional count components with short-term reversal characteristics
    # We look for consistency in price movement over a 30-bar window
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    raw_signal = up - dn
    
    # Weight signal by relative volume to emphasize high-conviction moves
    # This shifts the focus toward microstructure-backed price trends
    vol_weight = RANK(v)
    weighted_signal = raw_signal * vol_weight
    
    # Apply linear decay to prioritize recent data over distant history
    # This addresses the 40-bar decay horizon issue observed in the parent
    decayed_signal = DECAYLINEAR(weighted_signal, 30)
    
    # Volatility normalization: divide by trailing 20-bar return standard deviation
    # This dampens signals in noisy, high-volatility regimes where RankIC tends to collapse
    vol_scale = TS_STD(ret, 20)
    final_factor = decayed_signal / (vol_scale + 1e-9)
    
    return final_factor