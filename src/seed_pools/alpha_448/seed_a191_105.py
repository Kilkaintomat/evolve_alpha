"""GTJA #105: Guotai-Junan Alpha191 factor. Data: o v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (-1 * TS_CORR(RANK(o), RANK(v), 10)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
