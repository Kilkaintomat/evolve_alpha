"""GTJA #52: Guotai-Junan Alpha191 factor. Data: h l c."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return TS_SUM(GREATER(h - SHIFT((h + l + c) / 3, 10), 0.0), 260) / TS_SUM(GREATER(SHIFT((h + l + c) / 3, 10) - l, 0.0), 260) * 100
