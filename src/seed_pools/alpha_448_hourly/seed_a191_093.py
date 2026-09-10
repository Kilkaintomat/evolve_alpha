"""GTJA #93: Guotai-Junan Alpha191 factor. Data: o l."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    l = panel["low"].unstack("secid")
    return TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200)
