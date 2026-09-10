"""GTJA #159: Guotai-Junan Alpha191 factor. Data: c l h pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM
from seed_pools.ops import GREATER, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return ((c - TS_SUM(LESS(l, pc), 60)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 60) * 12 * 24 + (c - TS_SUM(LESS(l, pc), 120)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 120) * 6 * 24 + (c - TS_SUM(LESS(l, pc), 240)) / TS_SUM(GREATER(h, pc) - LESS(l, pc), 240) * 6 * 24) * 100 / (6 * 12 + 6 * 24 + 12 * 24)
