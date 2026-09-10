"""GTJA #132: Guotai-Junan Alpha191 factor. Data: val."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    val = panel["value"].unstack("secid")
    return TS_MEAN(val, 200)
