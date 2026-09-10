"""GTJA #170: Guotai-Junan Alpha191 factor. Data: c v h vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(1 / c) * v / TS_MEAN(v, 200) * (h * RANK(h - c) / (TS_SUM(h, 50) / 5)) - RANK(vw - SHIFT(vw, 50))
