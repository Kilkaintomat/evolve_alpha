"""GTJA #124: Guotai-Junan Alpha191 factor. Data: c vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (c - vw) / DECAYLINEAR(RANK(TS_MAX(c, 300)), 20)
