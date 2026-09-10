"""GTJA #82: Guotai-Junan Alpha191 factor. Data: h c l."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return SMA_CN((TS_MAX(h, 60) - c) / (TS_MAX(h, 60) - TS_MIN(l, 60)) * 100, 200, 1)
