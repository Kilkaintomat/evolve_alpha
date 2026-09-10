"""GTJA #130: Guotai-Junan Alpha191 factor. Data: h l v vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(DECAYLINEAR(TS_CORR((h + l) / 2, TS_MEAN(v, 400), 90), 100)) / RANK(DECAYLINEAR(TS_CORR(RANK(vw), RANK(v), 70), 30))
