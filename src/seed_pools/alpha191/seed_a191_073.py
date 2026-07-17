"""GTJA #73: Guotai-Junan Alpha191 factor. CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: c v vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (TS_RANK(DECAYLINEAR(DECAYLINEAR(TS_CORR(c, v, 10), 16), 4), 5) - RANK(DECAYLINEAR(vw.rolling(4, min_periods=2).corr(TS_MEAN(v, 30), pairwise=False), 3)))
