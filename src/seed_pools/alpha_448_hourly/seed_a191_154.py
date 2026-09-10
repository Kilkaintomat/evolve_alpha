"""GTJA #154: Guotai-Junan Alpha191 factor. Data: vw v."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_MIN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (vw - TS_MIN(vw, 160) < TS_CORR(vw, TS_MEAN(v, 1800), 180)).astype(float)
