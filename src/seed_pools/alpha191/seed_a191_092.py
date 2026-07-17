"""GTJA #92: Guotai-Junan Alpha191 factor. Data: c vw v."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA, DECAYLINEAR, TS_CORR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(DELTA(c * 0.35 + vw * 0.65, 2), 3)), TS_RANK(DECAYLINEAR(np.abs(TS_CORR(TS_MEAN(v, 180), c, 13)), 5), 15))
