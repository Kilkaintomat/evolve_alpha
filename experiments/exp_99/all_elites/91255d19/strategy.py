from __future__ import annotations

import pandas as pd

from helper import ZSCORE, DELTA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")             # скорректированные цены
    vol = panel["volume"].unstack("secid")               # объёмы в штуках
    # OBV: объём со знаком дневного хода. Replaced SIGN with DELTA for smoother price change detection.
    obv = (DELTA(px, 1) * vol.fillna(0.0)).cumsum()  # Use actual price change magnitude for OBV
    # месячный наклон OBV, нормированный средним объёмом. Changed normalization window to 21 for responsiveness.
    slope = DELTA(obv, 21) / (21.0 * TS_MEAN(vol, 21))   # Use a shorter window for volume normalization
    # ZSCORE instead of RANK for better cross-sectional comparability and outlier handling.
    return ZSCORE(slope)                                 # Standardize the slope values