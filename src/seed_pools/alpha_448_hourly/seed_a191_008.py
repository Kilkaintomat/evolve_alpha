"""GTJA #8: Guotai-Junan Alpha191 factor. Data: h l vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return RANK(-1 * DELTA((h + l) / 2 * 0.2 + vw * 0.8, 40))
