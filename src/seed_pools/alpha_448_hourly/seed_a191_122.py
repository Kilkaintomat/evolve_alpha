"""GTJA #122: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT, LOG
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (SMA_CN(SMA_CN(SMA_CN(LOG(c), 130, 2), 130, 2), 130, 2) - SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 130, 2), 130, 2), 130, 2), 10)) / SHIFT(SMA_CN(SMA_CN(SMA_CN(LOG(c), 130, 2), 130, 2), 130, 2), 10)
