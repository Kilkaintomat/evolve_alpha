"""GTJA #180: Guotai-Junan Alpha191 factor. Data: v c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return ((-1 * TS_RANK(np.abs(DELTA(c, 70)), 600)) * SIGN(DELTA(c, 70))).where(TS_MEAN(v, 200) < v, -1 * v)
