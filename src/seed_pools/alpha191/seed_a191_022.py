"""GTJA #22: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SMA_CN((c - TS_MEAN(c, 6)) / TS_MEAN(c, 6) - SHIFT((c - TS_MEAN(c, 6)) / TS_MEAN(c, 6), 3), 12, 1)
