"""GTJA #46: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (TS_MEAN(c, 30) + TS_MEAN(c, 60) + TS_MEAN(c, 120) + TS_MEAN(c, 240)) / (4 * c)
