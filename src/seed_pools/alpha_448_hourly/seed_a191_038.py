"""GTJA #38: Guotai-Junan Alpha191 factor. Data: h."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    return (-1 * DELTA(h, 20)).where(TS_SUM(h, 200) / 20 < h, 0.0)
