"""GTJA #165: Guotai-Junan Alpha191 factor. GTJA #165 SUMAC realised as a causal cumulative sum; the report leaves the MAX/MIN window implicit, taken as 48. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return ((TS_MAX((c - TS_MEAN(c, 48)).cumsum(), 48) - TS_MIN((c - TS_MEAN(c, 48)).cumsum(), 48)) / TS_STD(c, 48)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
