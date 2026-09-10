"""GTJA #61: Guotai-Junan Alpha191 factor. Data: vw l v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(DELTA(vw, 10), 120)), RANK(DECAYLINEAR(RANK(TS_CORR(l, TS_MEAN(v, 800), 80)), 170)))
