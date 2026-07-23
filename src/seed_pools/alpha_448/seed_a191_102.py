"""GTJA #102: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import SHIFT
from seed_pools.ops import GREATER, SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return SMA_CN(GREATER(v - SHIFT(v, 1), 0.0), 6, 1) / SMA_CN(np.abs(v - SHIFT(v, 1)), 6, 1) * 100
