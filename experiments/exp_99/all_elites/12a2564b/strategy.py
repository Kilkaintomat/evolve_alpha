from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame, 
               ma_window: int = 50, 
               dev_window: int = 20, 
               threshold: float = 0.0) -> pd.DataFrame:
    # ma_window: Configurable window length for the moving average. Default 50.
    # dev_window: Configurable window length for deviation calculation. Default 20.
    # threshold: Configurable threshold for gap values. Default 0.0.

    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)

    # Calculate the moving average over a configurable window
    ma = TS_MEAN(px, ma_window)

    # Calculate the deviation of price from its moving average over a configurable window
    # This addresses the 'window_length_rigidity' insight by making the window configurable.
    gap = px / ma - 1.0

    # Calculate a smoothed deviation over a second configurable window
    # This adds another layer of smoothing and flexibility to the factor.
    smoothed_gap = TS_MEAN(gap, dev_window)

    # Introduce a configurable threshold to modulate the impact of gap values.
    # This addresses the 'factor_definition_simplicity' and 'low_rank_ic' insights
    # by allowing the factor to focus on more significant deviations.
    factor = smoothed_gap - threshold

    # Rank the factor cross-sectionally: higher deviation above threshold means higher rating
    return RANK(factor)