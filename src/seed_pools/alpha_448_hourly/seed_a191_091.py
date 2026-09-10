"""GTJA #91: Guotai-Junan Alpha191 factor. Data: c v l."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MAX, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(c - TS_MAX(c, 50)) * RANK(TS_CORR(TS_MEAN(v, 400), l, 50))
