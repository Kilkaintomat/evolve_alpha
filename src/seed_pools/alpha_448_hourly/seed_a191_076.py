"""GTJA #76: Guotai-Junan Alpha191 factor. Data: c pc v."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    pc = c.shift(10)
    return TS_STD(np.abs(c / pc - 1) / v, 200) / TS_MEAN(np.abs(c / pc - 1) / v, 200)
