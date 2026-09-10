"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 200))) ** 2, 50))
