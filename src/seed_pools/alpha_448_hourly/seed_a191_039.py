"""GTJA #39: Guotai-Junan Alpha191 factor. Data: c vw o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (RANK(DECAYLINEAR(DELTA(c, 20), 80)) - RANK(DECAYLINEAR(TS_CORR(vw * 0.3 + o * 0.7, TS_SUM(TS_MEAN(v, 1800), 370), 140), 120)))
