"""GTJA #27: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import WMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return WMA_CN((c - SHIFT(c, 30)) / SHIFT(c, 30) * 100 + (c - SHIFT(c, 60)) / SHIFT(c, 60) * 100, 120)
