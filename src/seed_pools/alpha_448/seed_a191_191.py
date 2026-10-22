"""GTJA #191: Guotai-Junan Alpha191 factor. Data: v l h c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (TS_CORR(TS_MEAN(v, 20), l, 5) + (h + l) / 2 - c).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
