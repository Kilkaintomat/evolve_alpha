"""GTJA #23: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(1)
    return SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1) / (SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1) + SMA_CN(TS_STD(c, 20).where(c <= pc, 0.0), 20, 1)) * 100
