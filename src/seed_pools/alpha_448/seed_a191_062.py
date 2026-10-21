"""GTJA #62: Guotai-Junan Alpha191 factor. Data: h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (-1 * TS_CORR(h, RANK(v), 5)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
