"""GTJA #37: Guotai-Junan Alpha191 factor. Data: o ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return -1 * RANK(TS_SUM(o, 50) * TS_SUM(ret, 50) - SHIFT(TS_SUM(o, 50) * TS_SUM(ret, 50), 100))
