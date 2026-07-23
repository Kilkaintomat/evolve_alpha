"""GTJA #41: Guotai-Junan Alpha191 factor. Data: vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(TS_MAX(DELTA(vw, 3), 5))
