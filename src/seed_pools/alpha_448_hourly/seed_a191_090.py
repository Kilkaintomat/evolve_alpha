"""GTJA #90: Guotai-Junan Alpha191 factor. Data: vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(TS_CORR(RANK(vw), RANK(v), 50))
