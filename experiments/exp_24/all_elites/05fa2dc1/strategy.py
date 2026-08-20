from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_CORR, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for the signal calculation
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Calculate the price-volume correlation using a more stable 40-bar window
    # This captures the persistent relationship between opening price and volume
    corr_signal = TS_CORR(o, v, 40)

    # Calculate the 60-day median turnover to filter for liquid names
    # This acts as a quality gate, suppressing signals in names with erratic volume
    liq_filter = TS_MEAN(turnover, 60)

    # Compute the final alpha factor as negative correlation scaled by liquidity
    # The negative correlation coefficient suggests mean-reversion anomalies
    # We multiply by the liquid filter to prioritize high-conviction, liquid names
    factor = -1.0 * corr_signal * liq_filter

    # Return the result as a wide DataFrame
    return factor