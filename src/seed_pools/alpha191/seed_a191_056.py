"""GTJA #56: Guotai-Junan Alpha191 factor. Data: o h l v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (RANK(o - TS_MIN(o, 12)) < RANK(RANK(TS_CORR(TS_SUM((h + l) / 2, 19), TS_SUM(TS_MEAN(v, 40), 19), 13)) ** 5)).astype(float)
