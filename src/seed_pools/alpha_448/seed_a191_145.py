"""GTJA #145: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return ((TS_MEAN(v, 9) - TS_MEAN(v, 26)) / TS_MEAN(v, 12) * 100).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
