"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return SMA_CN(((h + l) / 2 - (SHIFT(h, 10) + SHIFT(l, 10)) / 2) * (h - l) / v, 150, 2)
