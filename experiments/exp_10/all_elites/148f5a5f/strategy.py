from __future__ import annotations

import pandas as pd

from helper import DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vol = panel["volume"].unstack("secid")          # дневные объёмы в штуках

    # Define window lengths for short and long term averages. Parameterized for tuning.
    short_window = 5
    long_window = 49

    # Calculate the short-term average volume using DECAYLINEAR to emphasize recent activity.
    # This captures the 'transient volume shock' more effectively than a simple mean.
    short_avg_vol = DECAYLINEAR(vol, short_window)

    # Calculate the long-term average volume using TS_MEAN as a baseline.
    long_avg_vol = TS_MEAN(vol, long_window)

    # The surge is the ratio of short-term (recent, decayed) volume to long-term (baseline) volume.
    # This identifies periods where recent volume is unusually high compared to its historical average.
    surge = short_avg_vol / long_avg_vol

    # Rank the surge values cross-sectionally. Higher surge (more attention) should rank higher.
    # This aligns with the hypothesis that high abnormal volume predicts appreciation.
    return RANK(surge)