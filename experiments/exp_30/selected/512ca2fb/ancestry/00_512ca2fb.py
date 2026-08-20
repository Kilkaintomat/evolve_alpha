from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')

    # 1. Amihud Illiquidity: Measures return per unit of value traded
    # Using 60-bar window for stability and microstructure sensitivity
    amihud = TS_MEAN(ret.abs() / (val + 1e-9), 60)
    
    # 2. Distance to High: Momentum-reversal anchor
    # Identifies stocks that are potentially overextended or underperforming relative to their peak
    dist_to_high = close / TS_MAX(high, 252)
    
    # 3. Combine microstructure and momentum components
    # Negative weighting on illiquidity targets mean reversion; anchor with distance to high
    raw_alpha = -1.0 * ZSCORE(amihud) + ZSCORE(dist_to_high)
    
    # 4. Signal Smoothing: Use 120-bar decay to drastically reduce turnover
    # Persistence is required to overcome the 3bp execution lag and turnover penalties
    smoothed_alpha = DECAYLINEAR(raw_alpha, 120)
    
    # Final cross-sectional normalization to ensure stable rank-based book selection
    return ZSCORE(smoothed_alpha)