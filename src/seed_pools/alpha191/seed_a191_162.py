"""GTJA #162: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MAX, TS_MIN
from seed_pools.ops import GREATER, SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(1)
    return (SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100 - TS_MIN(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12)) / (TS_MAX(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12) - TS_MIN(SMA_CN(GREATER(c - pc, 0.0), 12, 1) / SMA_CN(np.abs(c - pc), 12, 1) * 100, 12))
