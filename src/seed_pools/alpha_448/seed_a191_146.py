"""GTJA #146: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(1)
    return TS_MEAN((c - pc) / pc - SMA_CN((c - pc) / pc, 61, 2), 20) * ((c - pc) / pc - SMA_CN((c - pc) / pc, 61, 2)) / SMA_CN(SMA_CN((c - pc) / pc, 61, 2) ** 2, 60, 2)
