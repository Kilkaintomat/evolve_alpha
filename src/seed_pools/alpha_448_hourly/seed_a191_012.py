"""GTJA #12: Guotai-Junan Alpha191 factor. Data: o vw c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(o - TS_SUM(vw, 100) / 10) * (-1 * RANK(np.abs(c - vw)))
