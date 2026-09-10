"""GTJA #108: Guotai-Junan Alpha191 factor. Data: h vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(h - TS_MIN(h, 20)) ** RANK(TS_CORR(vw, TS_MEAN(v, 1200), 60))
