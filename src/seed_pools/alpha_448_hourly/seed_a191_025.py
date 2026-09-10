"""GTJA #25: Guotai-Junan Alpha191 factor. Data: c v ret."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return -1 * RANK(DELTA(c, 70) * (1 - RANK(DECAYLINEAR(v / TS_MEAN(v, 200), 90)))) * (1 + RANK(TS_SUM(ret, 2500)))
