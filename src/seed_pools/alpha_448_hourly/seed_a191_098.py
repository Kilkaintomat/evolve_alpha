"""GTJA #98: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MIN, TS_SUM, DELTA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (-1 * DELTA(c, 30)).where(DELTA(TS_SUM(c, 1000) / 100, 1000) / SHIFT(c, 1000) > 0.05, -1 * (c - TS_MIN(c, 1000)))
