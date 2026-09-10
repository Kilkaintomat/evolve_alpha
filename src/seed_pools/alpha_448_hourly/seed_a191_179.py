"""GTJA #179: Guotai-Junan Alpha191 factor. CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: vw v l."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(vw.rolling(40, min_periods=20).corr(v, pairwise=False)) * RANK(TS_CORR(RANK(l), RANK(TS_MEAN(v, 500)), 120))
