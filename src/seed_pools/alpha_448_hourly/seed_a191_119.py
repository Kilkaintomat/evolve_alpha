"""GTJA #119: Guotai-Junan Alpha191 factor. Data: vw v o."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_SUM, TS_RANK, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DECAYLINEAR(TS_CORR(vw, TS_SUM(TS_MEAN(v, 50), 260), 50), 70)) - RANK(DECAYLINEAR(TS_RANK(TS_MIN(TS_CORR(RANK(o), RANK(TS_MEAN(v, 150)), 210), 90), 70), 80))
