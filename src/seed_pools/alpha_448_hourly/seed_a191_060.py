"""GTJA #60: Guotai-Junan Alpha191 factor. Data: c l h v."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return TS_SUM(((c - l) - (h - c)) / (h - l) * v, 200)
