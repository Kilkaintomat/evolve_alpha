"""GTJA #138: Guotai-Junan Alpha191 factor. Data: l vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (RANK(DECAYLINEAR(DELTA(l * 0.7 + vw * 0.3, 3), 20)) - TS_RANK(DECAYLINEAR(TS_RANK(TS_CORR(TS_RANK(l, 8), TS_RANK(TS_MEAN(v, 60), 17), 5), 19), 16), 7))
