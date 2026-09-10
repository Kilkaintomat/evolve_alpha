"""GTJA #35: Guotai-Junan Alpha191 factor. Data: o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, DECAYLINEAR, TS_CORR
from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * LESS(RANK(DECAYLINEAR(DELTA(o, 10), 150)), RANK(DECAYLINEAR(TS_CORR(v, o, 170), 70)))
