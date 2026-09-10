"""GTJA #117: Guotai-Junan Alpha191 factor. Data: v c h l ret."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return TS_RANK(v, 320) * (1 - TS_RANK((c + h) - l, 160)) * (1 - TS_RANK(ret, 320))
