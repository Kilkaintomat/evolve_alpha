"""GTJA #83: Guotai-Junan Alpha191 factor. Data: h v."""
from __future__ import annotations

import pandas as pd

from helper import RANK
from seed_pools.ops import COVARIANCE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return -1 * RANK(COVARIANCE(RANK(h), RANK(v), 50))
