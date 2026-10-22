"""GTJA #80: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return ((v - SHIFT(v, 5)) / SHIFT(v, 5) * 100).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
