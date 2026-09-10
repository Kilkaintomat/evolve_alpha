"""GTJA #4: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return ((v / TS_MEAN(v, 200) >= 1.0).astype(float) * 2 - 1).where(TS_MEAN(c, 20) >= TS_MEAN(c, 80) - TS_STD(c, 80), 1.0).where(TS_MEAN(c, 80) + TS_STD(c, 80) >= TS_MEAN(c, 20), -1.0)
