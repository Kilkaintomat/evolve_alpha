"""GTJA #148: Guotai-Junan Alpha191 factor. Data: o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MIN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * (RANK(TS_CORR(o, TS_SUM(TS_MEAN(v, 600), 90), 60)) < RANK(o - TS_MIN(o, 140))).astype(float)
