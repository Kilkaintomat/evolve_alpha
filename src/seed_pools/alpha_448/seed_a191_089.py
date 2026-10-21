"""GTJA #89: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return 2 * (SMA_CN(c, 13, 2) - SMA_CN(c, 27, 2) - SMA_CN(SMA_CN(c, 13, 2) - SMA_CN(c, 27, 2), 10, 2))
