"""GTJA #142: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(TS_RANK(c, 100)) * RANK(DELTA(DELTA(c, 10), 10)) * RANK(TS_RANK(v / TS_MEAN(v, 200), 50))
