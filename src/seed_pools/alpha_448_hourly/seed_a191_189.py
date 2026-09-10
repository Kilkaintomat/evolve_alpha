"""GTJA #189: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return TS_MEAN(np.abs(c - TS_MEAN(c, 60)), 60)
