from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Abnormal Volume: volume / 60-day EMA to capture institutional flow
    # Using EMA as a faster, more responsive baseline than simple mean
    abnormal_vol = volume / (EMA(volume, 60) + 1e-9)

    # 2. Price Pressure: 20-day return mean-reversion
    # Capturing short-term price exhaustion, distinct from long-term momentum
    price_pressure = -1.0 * (ret - TS_MEAN(ret, 20))

    # 3. Composite Signal
    # Combine abnormal volume with price pressure, tanh scaled for boundary control
    # This interaction filters pressure by actual flow significance
    raw_alpha = np.tanh(ZSCORE(abnormal_vol)) + np.tanh(ZSCORE(price_pressure))

    # 4. Persistence Optimization
    # Using 63-day DECAYLINEAR (1 quarter) to balance responsiveness and turnover costs
    smoothed_alpha = DECAYLINEAR(raw_alpha, 63)

    # 5. Final Ranking for the cross-section
    return RANK(smoothed_alpha)