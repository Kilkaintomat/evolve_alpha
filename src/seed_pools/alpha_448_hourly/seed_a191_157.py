"""GTJA #157: Guotai-Junan Alpha191 factor. PROD and SUM over a window of 1 are identities (ops floor rolling min_periods at 2); collapsed to the inner term. Data: c ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_RANK, DELTA, SHIFT, LOG
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return LESS(RANK(RANK(LOG(TS_MIN(RANK(RANK(-1 * RANK(DELTA(c - 1, 50)))), 20)))), 5) + TS_RANK(SHIFT(-1 * ret, 60), 50)
