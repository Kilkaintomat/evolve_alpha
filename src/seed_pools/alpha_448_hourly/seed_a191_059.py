"""GTJA #59: Guotai-Junan Alpha191 factor. Data: c l h pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM
from seed_pools.ops import GREATER, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return TS_SUM((c - LESS(l, pc).where(c > pc, GREATER(h, pc))).where(c != pc, 0.0), 200)
