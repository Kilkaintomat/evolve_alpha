"""GTJA #26: Guotai-Junan Alpha191 factor. Data: c vw."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return TS_SUM(c, 70) / 7 - c + TS_CORR(vw, SHIFT(c, 50), 2300)
