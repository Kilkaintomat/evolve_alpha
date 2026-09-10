"""GTJA #141: Guotai-Junan Alpha191 factor. Data: h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(TS_CORR(RANK(h), RANK(TS_MEAN(v, 150)), 90))
