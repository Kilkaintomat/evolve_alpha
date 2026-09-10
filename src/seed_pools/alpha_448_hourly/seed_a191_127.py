"""GTJA #127: Guotai-Junan Alpha191 factor. GTJA #127 MEAN has no explicit window in the report; we use a trailing 12-bar mean. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return TS_MEAN((100 * (c - TS_MAX(c, 120)) / TS_MAX(c, 120)) ** 2, 120) ** 0.5
