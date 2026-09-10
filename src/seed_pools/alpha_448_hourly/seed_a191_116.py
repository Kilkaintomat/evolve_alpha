"""GTJA #116: Guotai-Junan Alpha191 factor. Data: c."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SLOPE_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    return SLOPE_T(c, 200)
