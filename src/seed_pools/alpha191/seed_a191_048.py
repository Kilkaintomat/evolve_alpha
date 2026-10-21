"""GTJA #48: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(SIGN(c - SHIFT(c, 1)) + SIGN(SHIFT(c, 1) - SHIFT(c, 2)) + SIGN(SHIFT(c, 2) - SHIFT(c, 3))) * TS_SUM(v, 5) / TS_SUM(v, 20)
