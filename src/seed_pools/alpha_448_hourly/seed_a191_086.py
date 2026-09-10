"""GTJA #86: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (-1 * (c - SHIFT(c, 10))).where((SHIFT(c, 200) - SHIFT(c, 100)) / 10 - (SHIFT(c, 100) - c) / 10 >= 0, 1.0).where((SHIFT(c, 200) - SHIFT(c, 100)) / 10 - (SHIFT(c, 100) - c) / 10 <= 0.25, -1.0)
