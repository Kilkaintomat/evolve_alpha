"""GTJA #168: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return -1 * v / TS_MEAN(v, 200)
