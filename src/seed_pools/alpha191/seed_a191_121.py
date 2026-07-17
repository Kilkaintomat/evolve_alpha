"""GTJA #121: Guotai-Junan Alpha191 factor. Data: vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(vw - TS_MIN(vw, 12)) ** TS_RANK(TS_CORR(TS_RANK(vw, 20), TS_RANK(TS_MEAN(v, 60), 2), 18), 3)
