"""GTJA #77: Guotai-Junan Alpha191 factor. CORR window 3 (<5) uses an inline min_periods-safe trailing rolling corr (ops.TS_CORR floors min_periods at 5). Data: h l vw v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DECAYLINEAR
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return LESS(RANK(DECAYLINEAR((h + l) / 2 - vw, 20)), RANK(DECAYLINEAR(((h + l) / 2).rolling(3, min_periods=2).corr(TS_MEAN(v, 40), pairwise=False), 6)))
