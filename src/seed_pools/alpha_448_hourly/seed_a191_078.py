"""GTJA #78: Guotai-Junan Alpha191 factor. Data: h l c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return ((h + l + c) / 3 - TS_MEAN((h + l + c) / 3, 120)) / (0.015 * TS_MEAN(np.abs(c - TS_MEAN((h + l + c) / 3, 120)), 120))
