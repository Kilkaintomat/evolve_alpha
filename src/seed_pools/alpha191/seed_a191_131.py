"""GTJA #131: Guotai-Junan Alpha191 factor. Data: vw c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DELTA(vw, 1)) ** TS_RANK(TS_CORR(c, TS_MEAN(v, 50), 18), 18)
