"""GTJA #146: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(10)
    return TS_MEAN((c - pc) / pc - SMA_CN((c - pc) / pc, 610, 2), 200) * ((c - pc) / pc - SMA_CN((c - pc) / pc, 610, 2)) / SMA_CN(SMA_CN((c - pc) / pc, 610, 2) ** 2, 600, 2)
