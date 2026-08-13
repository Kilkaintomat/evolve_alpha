from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_STD, EMA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Overnight Gap: Capture information diffusion from previous close to today open
    gap = (open_p / close.shift(1)) - 1.0
    
    # 2. VWAP-Close Divergence: Microstructure liquidity pressure
    # Scaled by rolling volatility to prioritize high-conviction signals
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    div_vol = vwap_div.rolling(20).std()
    vwap_divergence = vwap_div / (div_vol + 1e-6)
    
    # 3. Path Quality: Behavioral over-extension metric
    # Proximity to recent 20-bar high/low as a mean-reversion signal
    t_max = TS_MAX(high, 20)
    t_min = TS_MIN(low, 20)
    range_val = t_max - t_min
    path_quality = (close - t_min) / (range_val + 1e-6) - 0.5
    
    # 4. Synthesize factors into a single adaptive alpha
    # Combine gap, divergence, and path quality with short-term decay
    # Fast decay (8) addresses high autocorr and turnover concerns
    raw_signal = (gap - 0.3 * vwap_divergence + 0.2 * path_quality)
    smoothed_signal = DECAYLINEAR(raw_signal, 8)
    
    # Final cross-sectional normalization for ranking
    return ZSCORE(smoothed_signal)