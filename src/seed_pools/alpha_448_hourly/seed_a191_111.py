"""GTJA #111: Guotai-Junan Alpha191 factor. Data: v c l h."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return SMA_CN(v * ((c - l) - (h - c)) / (h - l), 110, 2) - SMA_CN(v * ((c - l) - (h - c)) / (h - l), 40, 2)
