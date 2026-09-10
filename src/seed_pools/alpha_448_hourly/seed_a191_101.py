"""GTJA #101: Guotai-Junan Alpha191 factor. Data: c v h vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (RANK(TS_CORR(c, TS_SUM(TS_MEAN(v, 300), 370), 150)) < RANK(TS_CORR(RANK(h * 0.1 + vw * 0.9), RANK(v), 110))).astype(float)
