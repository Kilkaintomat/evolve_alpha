"""GTJA #6: Guotai-Junan Alpha191 factor. Data: o h."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    return -1 * RANK(SIGN(DELTA(o * 0.85 + h * 0.15, 40)))
