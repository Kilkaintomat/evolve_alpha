"""GTJA #19: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (((c - SHIFT(c, 50)) / c).where(c != SHIFT(c, 50), 0.0)).where(c >= SHIFT(c, 50), (c - SHIFT(c, 50)) / SHIFT(c, 50))
