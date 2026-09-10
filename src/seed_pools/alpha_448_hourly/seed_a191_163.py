"""GTJA #163: Guotai-Junan Alpha191 factor. Data: ret v vw h c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return RANK(-1 * ret * TS_MEAN(v, 200) * vw * (h - c))
