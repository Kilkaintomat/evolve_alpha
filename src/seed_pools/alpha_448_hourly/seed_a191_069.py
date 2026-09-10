"""GTJA #69: Guotai-Junan Alpha191 factor. Data: o h l."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return (((TS_SUM(GREATER(h - o, o - SHIFT(o, 10)).where(o > SHIFT(o, 10), 0.0), 200) - TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200)) / TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200)).where(TS_SUM(GREATER(h - o, o - SHIFT(o, 10)).where(o > SHIFT(o, 10), 0.0), 200) != TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200), 0.0)).where(TS_SUM(GREATER(h - o, o - SHIFT(o, 10)).where(o > SHIFT(o, 10), 0.0), 200) <= TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200), (TS_SUM(GREATER(h - o, o - SHIFT(o, 10)).where(o > SHIFT(o, 10), 0.0), 200) - TS_SUM(GREATER(o - l, o - SHIFT(o, 10)).where(o < SHIFT(o, 10), 0.0), 200)) / TS_SUM(GREATER(h - o, o - SHIFT(o, 10)).where(o > SHIFT(o, 10), 0.0), 200))
