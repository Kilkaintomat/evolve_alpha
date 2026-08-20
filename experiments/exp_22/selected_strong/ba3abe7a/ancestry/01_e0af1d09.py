from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Macro context

    # 1. Trend: Beta-residual style momentum
    # Use 30-day slope of adj price as the trend component
    price_trend = SLOPE_T(c, 30)

    # 2. Overnight Gap: Capture microstructure information
    # (Open_t - Close_{t-1}) / Close_{t-1}
    gap = (o - c.shift(1)) / c.shift(1)

    # 3. Conviction: Abnormal volume using CS rank to identify institutional flows
    # Rank volume to identify relative liquidity shocks rather than absolute levels
    abnormal_v = RANK(v / EMA(v, 60))

    # 4. Macro-Interaction: Trend conditioning to reduce style crowding
    # Differentiate momentum based on sensitivity to foreign exchange regime
    macro_trend = SLOPE_T(usdrub, 20)
    combined_trend = price_trend * RANK(macro_trend)

    # 5. Volatility Normalization: Parkinson-based range dampener
    # Replace simple mean with a decay-weighted range to capture regimes better
    range_vol = (h / l).rolling(20).mean()
    
    # Apply non-linear dampening: use ZSCORE instead of raw ratio to handle outliers
    vol_dampener = ZSCORE(range_vol)

    # 6. Composite Alpha
    # Combine trend, macro, and conviction; penalize by volatility rank
    # Add gap component for overnight microstructure
    raw_signal = (combined_trend * abnormal_v) + gap
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 7. Final Ranking
    # Cross-sectional ordering pays in a long-only book
    return RANK(final_signal)