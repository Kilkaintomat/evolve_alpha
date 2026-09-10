"""GTJA #184: Guotai-Junan Alpha191 factor. Data: o c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    return RANK(TS_CORR(SHIFT(o - c, 10), c, 2000)) + RANK(o - c)
