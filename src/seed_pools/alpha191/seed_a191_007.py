"""GTJA #7: Guotai-Junan Alpha191 factor. Data: vw c v."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA
from seed_pools.ops import GREATER, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (RANK(GREATER(vw - c, 3)) + RANK(LESS(vw - c, 3))) * RANK(DELTA(v, 3))
