"""GTJA #125: Guotai-Junan Alpha191 factor. Data: vw v c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DECAYLINEAR(TS_CORR(vw, TS_MEAN(v, 800), 170), 200)) / RANK(DECAYLINEAR(DELTA(c * 0.5 + vw * 0.5, 30), 160))
