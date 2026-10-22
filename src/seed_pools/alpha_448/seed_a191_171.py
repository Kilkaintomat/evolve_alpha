"""GTJA #171: Guotai-Junan Alpha191 factor. Data: l c o h."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return (-1 * (l - c) * o ** 5 / ((c - h) * c ** 5)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
