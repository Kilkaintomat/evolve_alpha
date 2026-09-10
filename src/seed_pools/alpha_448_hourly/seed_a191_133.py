"""GTJA #133: Guotai-Junan Alpha191 factor. Data: h l."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import HIGHDAY, LOWDAY


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return (20 - HIGHDAY(h, 200)) / 20 * 100 - (20 - LOWDAY(l, 200)) / 20 * 100
