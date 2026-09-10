"""GTJA #5: Guotai-Junan Alpha191 factor. Data: v h."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * TS_MAX(TS_CORR(TS_RANK(v, 50), TS_RANK(h, 50), 50), 30)
