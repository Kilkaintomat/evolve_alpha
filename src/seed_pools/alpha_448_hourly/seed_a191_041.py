"""GTJA #41: Guotai-Junan Alpha191 factor. MAX(DELTA(VWAP,3),5) is TSMAX over a 5-bar window, not the elementwise maximum with the constant 5 (audit 2026-07-23). Data: vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(TS_MAX(DELTA(vw, 30), 50))
