"""GTJA #50: Guotai-Junan Alpha191 factor. Data: h l."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) - TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12)) / (TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l > SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12) + TS_SUM(GREATER(np.abs(h - SHIFT(h, 1)), np.abs(l - SHIFT(l, 1))).where(h + l < SHIFT(h, 1) + SHIFT(l, 1), 0.0), 12))
