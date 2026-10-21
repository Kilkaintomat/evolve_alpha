"""GTJA #98: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MIN, TS_SUM, DELTA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (-1 * DELTA(c, 3)).where(DELTA(TS_SUM(c, 100) / 100, 100) / SHIFT(c, 100) > 0.05, -1 * (c - TS_MIN(c, 100)))
