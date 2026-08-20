from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, RSQUARE_T, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Path Quality: Replace momentum with R^2 of log-price trend
    # Uses 60-day window to capture stable trends while reducing saturation issues
    log_c = np.log(c)
    trend_strength = RSQUARE_T(log_c, 60)
    
    # 2. Microstructure: Amihud liquidity proxy
    # Measures the cost of liquidity: lower is higher quality/lower impact
    # Using RANK to ensure stable cross-sectional distribution
    amihud = RANK(ret.abs() / (v + 1e-6))
    
    # 3. Liquidity-adjusted Momentum: Combine trend quality with liquidity
    # Low Amihud (high liquidity) stocks with strong trend R^2 are preferred
    # The inverse interaction (1 - amihud) targets high-liquidity names
    raw_signal = RANK(trend_strength) * (1.0 - amihud)
    
    # 4. Smoothing: Reduce DECAYLINEAR window to 15 to increase signal responsiveness
    # This balances the high autocorrelation (0.993) towards a more modern decay
    return RANK(DECAYLINEAR(raw_signal, 15))