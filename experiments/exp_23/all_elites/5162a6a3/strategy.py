from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and volume-related data for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Capture microstructure friction via price-VWAP divergence
    # This measures intra-day liquidity pressure; price deviation from VWAP is a proxy for order flow imbalance
    vwap_pressure = (close - vwap) / (vwap + 1e-12)

    # 2. Add relative volume component to refine signal quality
    # Normalizing by 60-day mean volume helps identify abnormal volume events which correlate with alpha decay
    # Using ZSCORE on this ratio ensures cross-sectional stability during market-wide volume spikes
    rel_volume = ZSCORE(volume / TS_MEAN(volume, 60))
    
    # 3. Combine microstructure pressure with liquidity significance
    # This hybrid signal prioritizes names with large price discrepancies occurring on above-average volume
    raw_signal = vwap_pressure * rel_volume

    # 4. Apply a moderate-horizon DECAYLINEAR (30 bars)
    # A 30-day window optimizes for the information decay horizon while keeping signal turnover manageable
    smoothed_signal = DECAYLINEAR(raw_signal, 30)

    # 5. Final cross-sectional normalization using ZSCORE
    # This flattens the signal distribution to enable consistent ranking in the long-only book
    return ZSCORE(smoothed_signal)