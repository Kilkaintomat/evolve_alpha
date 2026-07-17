"""GTJA #120: Guotai-Junan Alpha191 factor. Data: vw c."""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(vw - c) / RANK(vw + c)
