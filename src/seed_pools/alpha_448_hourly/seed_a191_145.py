"""GTJA #145: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return (TS_MEAN(v, 90) - TS_MEAN(v, 260)) / TS_MEAN(v, 120) * 100
