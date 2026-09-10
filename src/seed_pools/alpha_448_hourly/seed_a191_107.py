"""GTJA #107: Guotai-Junan Alpha191 factor. Data: o h c l."""
from __future__ import annotations

import pandas as pd

from helper import RANK, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return -1 * RANK(o - SHIFT(h, 10)) * RANK(o - SHIFT(c, 10)) * RANK(o - SHIFT(l, 10))
