"""GTJA #121: Guotai-Junan Alpha191 factor. Data: vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(vw - TS_MIN(vw, 120)) ** TS_RANK(TS_CORR(TS_RANK(vw, 200), TS_RANK(TS_MEAN(v, 600), 20), 180), 30)
