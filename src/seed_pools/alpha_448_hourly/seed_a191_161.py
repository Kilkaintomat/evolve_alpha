"""GTJA #161: Guotai-Junan Alpha191 factor. Data: h l c pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return TS_MEAN(GREATER(GREATER(h - l, np.abs(pc - h)), np.abs(pc - l)), 120)
