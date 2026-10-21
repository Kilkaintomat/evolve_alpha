"""GTJA #46: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return (TS_MEAN(c, 3) + TS_MEAN(c, 6) + TS_MEAN(c, 12) + TS_MEAN(c, 24)) / (4 * c)
