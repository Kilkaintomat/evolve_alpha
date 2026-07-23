"""GTJA #7: Guotai-Junan Alpha191 factor. Data: vw c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (RANK(TS_MAX(vw - c, 3)) + RANK(TS_MIN(vw - c, 3))) * RANK(DELTA(v, 3))
