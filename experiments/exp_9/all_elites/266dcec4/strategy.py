from __future__ import annotations

import pandas as pd

from helper import ZSCORE, DELTA, TS_MEAN, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # скорректированные цены
    vol = panel["volume"].unstack("secid")  # объёмы в штуках

    # --- Tunable Parameters ---
    # Tunable window for OBV slope calculation. This allows for optimization of responsiveness vs stability.
    obv_slope_window_length = 20  # Reverted to 20 for initial tuning, based on parent lineage insights.
    # Tunable window for OBV slope normalization by mean volume. This allows for optimization.
    obv_norm_window_length = 20  # Reverted to 20 for initial tuning, based on parent lineage insights.

    # OBV: объём со знаком дневного хода. Reverted to SIGN for traditional OBV calculation.
    obv = (SIGN(DELTA(px, 1)) * vol.fillna(0.0)).cumsum()  # Use SIGN for traditional OBV
    # месячный наклон OBV, нормированный средним объёмом. Uses tunable window lengths.
    # Added a check to prevent division by zero for the normalization factor.
    normalization_factor = TS_MEAN(vol, obv_norm_window_length)
    # Replace zero normalization factors with a small epsilon to avoid division by zero.
    normalization_factor = normalization_factor.replace(0, 1e-9)
    slope = DELTA(obv, obv_slope_window_length) / (obv_slope_window_length * normalization_factor)
    # ZSCORE instead of RANK for better cross-sectional comparability and outlier handling.
    return ZSCORE(slope)  # Standardize the slope values