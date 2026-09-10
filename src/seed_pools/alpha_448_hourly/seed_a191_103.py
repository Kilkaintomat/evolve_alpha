"""GTJA #103: Guotai-Junan Alpha191 factor. Data: l."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import LOWDAY


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    l = panel["low"].unstack("secid")
    return (20 - LOWDAY(l, 200)) / 20 * 100
