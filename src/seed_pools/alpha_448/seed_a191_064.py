"""GTJA #64: Guotai-Junan Alpha191 factor. CORR windows 4 (<5) use inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5); MAX(...,13) inside is TSMAX over 13 bars, the outer MAX(a,b) of two branches stays elementwise (audit 2026-07-23). Data: vw v c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_MAX, DECAYLINEAR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(RANK(vw).rolling(4, min_periods=2).corr(RANK(v), pairwise=False), 4)), RANK(DECAYLINEAR(TS_MAX(RANK(c).rolling(4, min_periods=2).corr(RANK(TS_MEAN(v, 60)), pairwise=False), 13), 14)))
