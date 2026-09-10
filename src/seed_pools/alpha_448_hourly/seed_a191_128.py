"""GTJA #128: Guotai-Junan Alpha191 factor. Data: h l c v."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return 100 - 100 / (1 + TS_SUM(((h + l + c) / 3 * v).where((h + l + c) / 3 > SHIFT((h + l + c) / 3, 10), 0.0), 140) / TS_SUM(((h + l + c) / 3 * v).where((h + l + c) / 3 < SHIFT((h + l + c) / 3, 10), 0.0), 140))
