"""GTJA #73: Guotai-Junan Alpha191 factor. CORR window 4 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: c v vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (TS_RANK(DECAYLINEAR(DECAYLINEAR(TS_CORR(c, v, 100), 160), 40), 50) - RANK(DECAYLINEAR(vw.rolling(40, min_periods=20).corr(TS_MEAN(v, 300), pairwise=False), 30)))
