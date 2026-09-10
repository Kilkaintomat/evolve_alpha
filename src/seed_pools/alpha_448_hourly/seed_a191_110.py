"""GTJA #110: Guotai-Junan Alpha191 factor. Data: h c l pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return TS_SUM(GREATER(h - pc, 0.0), 200) / TS_SUM(GREATER(pc - l, 0.0), 200) * 100
