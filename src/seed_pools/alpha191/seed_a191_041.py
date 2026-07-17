"""GTJA #41: Guotai-Junan Alpha191 factor. Data: vw."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")
    return -1 * RANK(GREATER(DELTA(vw, 3), 5))
