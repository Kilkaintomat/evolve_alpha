"""GTJA #123: Guotai-Junan Alpha191 factor. Data: h l v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * (RANK(TS_CORR(TS_SUM((h + l) / 2, 200), TS_SUM(TS_MEAN(v, 600), 200), 90)) < RANK(TS_CORR(l, v, 60))).astype(float)
