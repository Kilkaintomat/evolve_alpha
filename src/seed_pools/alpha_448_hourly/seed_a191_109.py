"""GTJA #109: Guotai-Junan Alpha191 factor. Data: h l."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return SMA_CN(h - l, 100, 2) / SMA_CN(SMA_CN(h - l, 100, 2), 100, 2)
