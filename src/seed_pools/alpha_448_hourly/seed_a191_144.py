"""GTJA #144: Guotai-Junan Alpha191 factor. Data: c pc val."""
from __future__ import annotations

import numpy as np
import pandas as pd

from seed_pools.ops import COUNT, SUMIF


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    val = panel["value"].unstack("secid")
    pc = c.shift(10)
    return SUMIF(np.abs(c / pc - 1) / val, c < pc, 200) / COUNT(c < pc, 200)
