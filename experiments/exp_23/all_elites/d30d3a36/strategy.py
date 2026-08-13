from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and value data for microstructure analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Short-term microstructure reversal (3-day)
    # Reversal is a robust alpha source for microstructure frictions
    reversal_signal = -1 * ret.rolling(3).mean()
    
    # 2. Amihud liquidity proxy: abs(ret)/value
    # Higher values indicate illiquidity; normalization with RANK stabilizes it
    amihud = abs(ret) / (val + 1e-8)
    liquidity_score = RANK(amihud)
    
    # 3. Liquidity-conditioned interaction
    # Combine reversal with liquidity risk-premium
    raw_alpha = reversal_signal / (liquidity_score + 1e-8)
    
    # 4. Rank-based normalization
    # Ensures cross-sectional stability and mitigates outliers
    ranked_raw = RANK(raw_alpha)
    
    # 5. Volatility adjustment to normalize for idiosyncratic risk
    # Use 20-day volatility for regime-stable risk scaling
    vol = TS_STD(ret, 20)
    scaled_alpha = ranked_raw / (vol + 1e-8)
    
    # 6. Apply smoothing matching the 2.5-bar decay horizon
    # 10-bar window provides enough signal persistence without excess lag
    smoothed_alpha = DECAYLINEAR(scaled_alpha, 10)
    
    # 7. Final cross-sectional rank for market-neutral output
    return RANK(smoothed_alpha)