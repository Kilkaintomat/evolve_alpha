"""GTJA #33: Guotai-Junan Alpha191 factor. Data: l ret v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_SUM, TS_RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return (-1 * TS_MIN(l, 50) + SHIFT(TS_MIN(l, 50), 50)) * RANK((TS_SUM(ret, 2400) - TS_SUM(ret, 200)) / 220) * TS_RANK(v, 50)
