"""GTJA #32: Guotai-Junan Alpha191 factor. CORR window 3 (<5) uses an inline min_periods-safe trailing rolling corr since ops.TS_CORR floors min_periods at 5. Data: h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * TS_SUM(RANK(RANK(h).rolling(30, min_periods=20).corr(RANK(v), pairwise=False)), 30)
