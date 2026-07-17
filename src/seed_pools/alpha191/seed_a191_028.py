"""GTJA #28: Guotai-Junan Alpha191 factor. Data: c l h."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return 3 * SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1) - 2 * SMA_CN(SMA_CN((c - TS_MIN(l, 9)) / (TS_MAX(h, 9) - TS_MIN(l, 9)) * 100, 3, 1), 3, 1)
