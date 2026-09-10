"""GTJA #136: Guotai-Junan Alpha191 factor. Data: ret o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return -1 * RANK(DELTA(ret, 30)) * TS_CORR(o, v, 100)
