from __future__ import annotations
import pandas as pd
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields into wide format: (timestamp x secid)
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    # Use turnover (volume / shares outstanding) as it is more comparable than raw volume
    turn = panel["turnover"].unstack("secid")
    
    # Calculate the mid-price displacement over 10 bars (one trading day)
    # This measures the distance between current typical price and yesterday's typical price
    mid_price = (h + l) / 2
    displacement = mid_price - (SHIFT(h, 10) + SHIFT(l, 10)) / 2
    
    # Calculate the range-based volatility component
    price_range = h - l
    
    # Normalize the volume component using TS_RANK to find 'abnormal' liquidity
    # High TS_RANK(turn, 60) means current volume is high relative to the last week
    # We use (1 + TS_RANK) to avoid division by zero and dampen the signal on high-volume days
    rel_vol = 1 + TS_RANK(turn, 60)
    
    # Combine the components: (Price Change * Range) / Relative Volume Rank
    # This targets price breakouts that occur on moderate volume, or penalizes
    # exhausted moves on extremely high volume.
    raw_signal = (displacement * price_range) / rel_vol
    
    # Apply SMA_CN smoothing to reduce noise and lower annual turnover
    # Window=40 bars (4 days) is a balance between responsiveness and stability
    smoothed_signal = SMA_CN(raw_signal, 40, 2)
    
    # Final cross-sectional RANK to ensure the factor is well-behaved for RankIC
    # and comparable across different market regimes.
    return RANK(smoothed_signal)