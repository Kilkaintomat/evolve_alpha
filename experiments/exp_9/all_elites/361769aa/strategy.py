from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, EMA, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # Adjusted close prices for price change calculation
    vol = panel["volume"].unstack("secid")    # Volume in shares

    # Calculate daily price change sign
    # SIGN(DELTA(px, 1)) gives +1 for up days, -1 for down days, 0 for no change
    price_direction = SIGN(DELTA(px, 1))

    # Calculate On-Balance Volume (OBV)
    # Volume is added on up days, subtracted on down days. fillna(0.0) handles missing volume data.
    # cumsum() ensures a causal, trailing accumulation
    obv = (price_direction * vol.fillna(0.0)).cumsum()

    # Calculate a smoothed OBV using Exponential Moving Average (EMA)
    # EMA is chosen for its smoothing properties and responsiveness compared to simple moving averages.
    # A window of 60 bars provides a medium-term trend indication, aiming for 'slow and smooth'.
    smoothed_obv = EMA(obv, 60)

    # Calculate the slope of the smoothed OBV using DELTA over a shorter period
    # A DELTA of 10 bars captures recent momentum in the smoothed OBV.
    obv_slope = DELTA(smoothed_obv, 10)

    # Normalize the OBV slope by its trailing standard deviation
    # Normalizing by TS_STD(obv, 60) adjusts for the volatility of the OBV signal itself,
    # making the factor more robust across different securities and market conditions.
    # Adding a small epsilon to the denominator prevents division by zero.
    normalized_obv_slope = obv_slope / (TS_STD(obv, 60) + 1e-6)

    # Rank the normalized OBV slope cross-sectionally
    # Higher ranks indicate stronger positive OBV slope, suggesting accumulation and potential outperformance.
    return RANK(normalized_obv_slope)