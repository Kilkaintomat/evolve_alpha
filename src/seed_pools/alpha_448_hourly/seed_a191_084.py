"""GTJA #84: Guotai-Junan Alpha191 factor. Data: c v pc."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    pc = c.shift(10)
    return TS_SUM(v.where(c > pc, (-v).where(c < pc, 0.0)), 200)
