"""GTJA #42: Guotai-Junan Alpha191 factor. Data: h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(TS_STD(h, 100)) * TS_CORR(h, v, 100)
