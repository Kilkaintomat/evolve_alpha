"""GTJA #164: Guotai-Junan Alpha191 factor. Data: c pc h l."""
from __future__ import annotations

import pandas as pd

from helper import TS_MIN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return SMA_CN(((1 / (c - pc)).where(c > pc, 1.0) - TS_MIN((1 / (c - pc)).where(c > pc, 1.0), 120)) / (h - l) * 100, 130, 2)
