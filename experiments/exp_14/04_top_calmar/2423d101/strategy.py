from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract inputs avoiding future look-ahead
    px = panel["adj_close"].unstack("secid")          # adjusted closes for trends
    val = panel["value"].unstack("secid")              # ruble value turnover

    # 2. Ruble-denominated surge proxy: short-term activity to medium-term baseline
    # Stabilizes raw value spikes and captures relative attention surges
    val_surge = TS_MEAN(val, 5) / TS_MEAN(val, 63).replace(0, np.nan)
    
    # Normalize the surge cross-sectionally per bar to prevent leverage/outlier dominance
    norm_surge = ZSCORE(val_surge)

    # 3. Smoother Trend Classifier: Price relative to its 20-day moving average
    # Avoids the noisy binary step of SIGN(DELTA) and measures trend magnitude
    ma_20 = TS_MEAN(px, 20).replace(0, np.nan)
    smooth_trend = px / ma_20 - 1.0
    
    # Cross-sectionally normalize the trend metric to keep it balanced
    norm_trend = ZSCORE(smooth_trend)

    # 4. Integrate normalized trend and normalized surge
    # Captures high-conviction volume-backed trend moves
    combined_pressure = norm_trend * norm_surge

    # 5. Slow down signal transition to reduce turnover costs
    # Applying a 63-day linear decay filter significantly dampens high-frequency churn
    smoothed_factor = DECAYLINEAR(combined_pressure, 63)

    # 6. Rank cross-sectionally to obtain balanced long weights
    return RANK(smoothed_factor)