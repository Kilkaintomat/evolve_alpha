"""GTJA #183: Guotai-Junan Alpha191 factor. GTJA #183 SUMAC realised as a causal cumulative sum; report window for MAX/MIN taken as 24. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return ((TS_MAX((c - TS_MEAN(c, 24)).cumsum(), 24) - TS_MIN((c - TS_MEAN(c, 24)).cumsum(), 24)) / TS_STD(c, 24)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
