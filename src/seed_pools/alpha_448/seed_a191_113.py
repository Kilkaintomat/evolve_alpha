"""GTJA #113: Guotai-Junan Alpha191 factor. CORR window 2 (<5) uses inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (-1 * RANK(TS_SUM(SHIFT(c, 5), 20) / 20) * c.rolling(2, min_periods=2).corr(v, pairwise=False) * RANK(TS_SUM(c, 5).rolling(2, min_periods=2).corr(TS_SUM(c, 20), pairwise=False))).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
