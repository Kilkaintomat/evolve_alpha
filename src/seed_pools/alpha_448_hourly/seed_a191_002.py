"""GTJA #2: Guotai-Junan Alpha191 factor. Data: c l h."""
from __future__ import annotations

import pandas as pd

from helper import DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return -1 * DELTA(((c - l) - (h - c)) / (h - l), 10)
