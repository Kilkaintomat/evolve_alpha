"""GTJA #152: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SMA_CN(TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 90), 10), 90, 1), 10), 120) - TS_MEAN(SHIFT(SMA_CN(SHIFT(c / SHIFT(c, 90), 10), 90, 1), 10), 260), 90, 1)
