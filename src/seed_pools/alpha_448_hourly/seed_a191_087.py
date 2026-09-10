"""GTJA #87: Guotai-Junan Alpha191 factor. Data: vw l o h."""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_RANK, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * (RANK(DECAYLINEAR(DELTA(vw, 40), 70)) + TS_RANK(DECAYLINEAR((l - vw) / (o - (h + l) / 2), 110), 70))
