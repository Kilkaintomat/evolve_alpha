"""GTJA #155: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return SMA_CN(v, 13, 2) - SMA_CN(v, 27, 2) - SMA_CN(SMA_CN(v, 13, 2) - SMA_CN(v, 27, 2), 10, 2)
