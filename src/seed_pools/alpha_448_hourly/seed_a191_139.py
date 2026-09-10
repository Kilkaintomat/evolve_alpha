"""GTJA #139: Guotai-Junan Alpha191 factor. Data: o v."""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * TS_CORR(o, v, 100)
