"""GTJA #85: Guotai-Junan Alpha191 factor. Data: v c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return TS_RANK(v / TS_MEAN(v, 200), 200) * TS_RANK(-1 * DELTA(c, 70), 80)
