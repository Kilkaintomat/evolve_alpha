"""GTJA #7: Guotai-Junan Alpha191 factor. MAX(x,3)/MIN(x,3) here are TSMAX/TSMIN over a 3-bar window, not the elementwise maximum with the constant 3 (audit 2026-07-23). Data: vw c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, TS_MIN, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (RANK(TS_MAX(vw - c, 30)) + RANK(TS_MIN(vw - c, 30))) * RANK(DELTA(v, 30))
