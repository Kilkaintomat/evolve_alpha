"""GTJA #95: Guotai-Junan Alpha191 factor. Data: val."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    val = panel["value"].unstack("secid")
    return TS_STD(val, 200)
