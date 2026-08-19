from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    pc = SHIFT(c, 1)
    
    # 1. Capture overnight gap: distinct structural liquidity anomaly
    # Reversing the overnight gap is a known short-term reversal mechanism
    overnight_gap = (o - pc) / pc
    
    # 2. Capture price-volume interaction: turnover-weighted reversal
    # Prioritize reversal where volume is high, indicating price-discovery pressure
    # Use 10-bar window to reduce signal lag compared to 60-bar MIN
    price_change = (c / pc) - 1
    volume_rank = RANK(v.rolling(10).median())
    vol_weighted_reversal = -1 * price_change * volume_rank
    
    # 3. Combine components
    # Blend gap reversal and price-volume pressure to capture broader microstructure
    raw_alpha = -0.4 * overnight_gap + 0.6 * vol_weighted_reversal
    
    # 4. Smoothing: reduce to 10 bars to improve RankIC/recency without excessive churning
    # This balances the turnover regularizer penalty with the need for alpha decay
    smoothed_alpha = DECAYLINEAR(raw_alpha, 10)
    
    # 5. Final cross-sectional normalization ensures the ranking is stable for the long-only book
    return ZSCORE(smoothed_alpha)