"""GTJA #99: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK
from seed_pools.ops import COVARIANCE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(COVARIANCE(RANK(c), RANK(v), 50))
