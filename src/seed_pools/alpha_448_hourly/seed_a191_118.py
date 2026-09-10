"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return TS_SUM(h - o, 200) / TS_SUM(o - l, 200) * 100
