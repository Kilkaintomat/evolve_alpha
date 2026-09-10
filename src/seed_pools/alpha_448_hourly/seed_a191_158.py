"""GTJA #158: Guotai-Junan Alpha191 factor. Data: h c l."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return ((h - SMA_CN(c, 150, 2)) - (l - SMA_CN(c, 150, 2))) / c
