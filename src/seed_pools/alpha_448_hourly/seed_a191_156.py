"""GTJA #156: Guotai-Junan Alpha191 factor. Data: vw o l."""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, DECAYLINEAR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    l = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return -1 * GREATER(RANK(DECAYLINEAR(DELTA(vw, 50), 30)), RANK(DECAYLINEAR(-1 * DELTA(o * 0.15 + l * 0.85, 20) / (o * 0.15 + l * 0.85), 30)))
