"""GTJA #45: Guotai-Junan Alpha191 factor. Data: c o vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DELTA(c * 0.6 + o * 0.4, 10)) * RANK(TS_CORR(vw, TS_MEAN(v, 1500), 150))
