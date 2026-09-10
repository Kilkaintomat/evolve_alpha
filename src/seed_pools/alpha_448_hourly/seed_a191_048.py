"""GTJA #48: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(SIGN(c - SHIFT(c, 10)) + SIGN(SHIFT(c, 10) - SHIFT(c, 20)) + SIGN(SHIFT(c, 20) - SHIFT(c, 30))) * TS_SUM(v, 50) / TS_SUM(v, 200)
