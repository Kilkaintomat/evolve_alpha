"""GTJA #115: Guotai-Junan Alpha191 factor. Data: h c v l."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return RANK(TS_CORR(h * 0.9 + c * 0.1, TS_MEAN(v, 300), 100)) ** RANK(TS_CORR(TS_RANK((h + l) / 2, 40), TS_RANK(v, 100), 70))
