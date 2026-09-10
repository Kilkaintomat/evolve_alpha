"""GTJA #114: Guotai-Junan Alpha191 factor. Data: h l c v vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(SHIFT((h - l) / (TS_SUM(c, 50) / 5), 20)) * RANK(RANK(v)) / ((h - l) / (TS_SUM(c, 50) / 5) / (vw - c))
