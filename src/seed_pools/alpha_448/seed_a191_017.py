"""GTJA #17: Guotai-Junan Alpha191 factor. Data: vw c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (RANK(vw - TS_MAX(vw, 15)) ** DELTA(c, 5)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
