"""GTJA #104: Guotai-Junan Alpha191 factor. Data: h v c."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (-1 * DELTA(TS_CORR(h, v, 5), 5) * RANK(TS_STD(c, 20))).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
