"""GTJA #123: Guotai-Junan Alpha191 factor. Data: h l v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * (RANK(TS_CORR(TS_SUM((h + l) / 2, 20), TS_SUM(TS_MEAN(v, 60), 20), 9)) < RANK(TS_CORR(l, v, 6))).astype(float)
