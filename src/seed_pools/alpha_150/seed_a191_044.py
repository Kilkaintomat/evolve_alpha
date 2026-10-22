"""GTJA #44: Guotai-Junan Alpha191 factor. Data: l v vw."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return TS_RANK(DECAYLINEAR(TS_CORR(l, TS_MEAN(v, 10), 7), 6), 4) + TS_RANK(DECAYLINEAR(DELTA(vw, 3), 10), 15)
