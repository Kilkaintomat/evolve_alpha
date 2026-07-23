from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_MEAN, TS_STD, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # скорректированные цены
    vol = panel["volume"].unstack("secid")  # объёмы в штуках

    # OBV calculation: accumulate volume on up days and subtract on down days
    # Using DELTA(px, 2) to determine up/down day to filter some noise
    obv = (SIGN(DELTA(px, 2)) * vol.fillna(0.0)).cumsum()  # OBV: объём со знаком дневного хода, накопительно

    # Calculate OBV slope over a 10-day window, normalized by 30-day mean volume
    # Adjusted window lengths based on window_period_tuning insight for better responsiveness
    obv_slope = DELTA(obv, 10) / (10.0 * TS_MEAN(vol, 30))  # 10-day slope of OBV, normalized by mean volume

    # Calculate slow price momentum: Z-score of 63-day return
    # Introduces a complementary alpha mechanism as suggested by momentum_interaction insight
    ret_63d = px.pct_change(63)  # 63-day price return
    momentum_factor = ZSCORE(ret_63d)  # Z-score normalize the 63-day return

    # Combine OBV slope and price momentum linearly
    # Equal weighting for an initial hybrid approach to improve overall fitness and ic_tstat
    combined_factor = 0.5 * ZSCORE(obv_slope) + 0.5 * momentum_factor

    # Rank the combined factor cross-sectionally
    return RANK(combined_factor)