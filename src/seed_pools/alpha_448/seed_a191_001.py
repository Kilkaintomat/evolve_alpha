"""GTJA #1: Guotai-Junan Alpha191 factor. Data: v c o."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (-1 * TS_CORR(RANK(DELTA(LOG(v), 1)), RANK((c - o) / o), 6)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
