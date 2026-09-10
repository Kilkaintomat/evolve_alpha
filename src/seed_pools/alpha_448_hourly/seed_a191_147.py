"""GTJA #147: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN
from seed_pools.ops import SLOPE_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SLOPE_T(TS_MEAN(c, 120), 120)
