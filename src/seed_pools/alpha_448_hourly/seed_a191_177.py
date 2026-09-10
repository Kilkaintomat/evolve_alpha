"""GTJA #177: Guotai-Junan Alpha191 factor. Data: h."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import HIGHDAY


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    return (20 - HIGHDAY(h, 200)) / 20 * 100
