"""GTJA #74: Guotai-Junan Alpha191 factor. Data: l vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(TS_CORR(TS_SUM(l * 0.35 + vw * 0.65, 20), TS_SUM(TS_MEAN(v, 40), 20), 7)) + RANK(TS_CORR(RANK(vw), RANK(v), 6))
