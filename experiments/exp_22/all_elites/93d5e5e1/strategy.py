from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_RANK, DECAYLINEAR, EMA, TS_STD, TS_SUM, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and minimize memory footprint
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate internal liquidity/volatility measure
    rng = (h - lo) / c
    vol_scale = TS_STD(rng, 20).replace(0.0, np.nan)
    
    # Microstructure inefficiency: close vs vwap normalized by price range
    # Captures price pressure as a liquidity-adjusted residual
    micro_spread = (vw - c) / (c * vol_scale + 1e-9)
    
    # Relative volume normalization
    vol_norm = v / EMA(v, 60)
    
    # Combine into structural alpha
    # Uses rank to ensure robustness to outliers
    alpha = RANK(micro_spread) * RANK(vol_norm)
    
    # Apply macro-tilt: trend of USDRUB influences local relative value
    # Using 20-day trailing mean to define the trend direction
    fx_trend = (fx / SHIFT(fx, 20)) - 1.0
    alpha = alpha * fx_trend
    
    # Apply heavy smoothing to satisfy the need for low turnover (≥0.9 autocorr)
    # 40-day decay linear reduces churn while keeping the signal responsive
    smoothed_alpha = DECAYLINEAR(alpha, 40)
    
    return smoothed_alpha