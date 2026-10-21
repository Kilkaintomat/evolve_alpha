"""GTJA #185: Guotai-Junan Alpha191 factor. Data: o c."""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    return RANK(-1 * (1 - o / c) ** 2)
