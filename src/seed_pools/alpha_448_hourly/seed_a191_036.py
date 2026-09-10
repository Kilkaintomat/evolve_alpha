"""GTJA #36: Guotai-Junan Alpha191 factor. Data: v vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(TS_SUM(TS_CORR(RANK(v), RANK(vw), 60), 20))
