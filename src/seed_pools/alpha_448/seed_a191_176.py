"""GTJA #176: Guotai-Junan Alpha191 factor. Data: c l h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (TS_CORR(RANK((c - TS_MIN(l, 12)) / (TS_MAX(h, 12) - TS_MIN(l, 12))), RANK(v), 6)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
