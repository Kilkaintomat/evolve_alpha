"""GTJA #113: Guotai-Junan Alpha191 factor. CORR window 2 (<5) uses inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(TS_SUM(SHIFT(c, 50), 200) / 20) * c.rolling(20, min_periods=20).corr(v, pairwise=False) * RANK(TS_SUM(c, 50).rolling(20, min_periods=20).corr(TS_SUM(c, 200), pairwise=False))
