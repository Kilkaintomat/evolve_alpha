from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Intraday mean-reversion proxy
    # Use relative deviation from VWAP to bound signal influence cross-sectionally
    intraday_pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Overnight positioning: Gap analysis
    # Normalize gap by previous close to ensure relative magnitude consistency
    prev_c = SHIFT(c, 1)
    overnight_gap = (o / (prev_c + 1e-9)) - 1.0
    
    # 3. Amihud Illiquidity Proxy: Filter against high price-impact names
    # High values indicate lower liquidity/higher cost; inverted to bias towards liquid names
    amihud = 1.0 / (np.abs(ret) * val + 1e-9)
    
    # 4. Signal construction: Combine components and scale for liquidity
    # Use direct summation of ZSCORES to maintain cross-sectional standardization
    combined_signal = (ZSCORE(intraday_pressure) + ZSCORE(overnight_gap)) * ZSCORE(amihud)
    
    # 5. Persistence: EMA smoothing tuned to decay horizon (15)
    # 15-bar window captures short-term microstructure persistence while minimizing churn
    smoothed_alpha = EMA(combined_signal, 15)

    # 6. Return RANK to provide a stable, bounded cross-sectional signal for the long-only book
    return RANK(smoothed_alpha)