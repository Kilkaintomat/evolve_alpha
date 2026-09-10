"""GTJA #140: Guotai-Junan Alpha191 factor. Data: o l h c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return LESS(RANK(DECAYLINEAR((RANK(o) + RANK(l)) - (RANK(h) + RANK(c)), 80)), TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 80), TS_RANK(TS_MEAN(v, 600), 200), 80), 70), 30))
