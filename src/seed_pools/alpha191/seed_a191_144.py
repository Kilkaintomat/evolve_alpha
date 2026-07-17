"""GTJA #144: Guotai-Junan Alpha191 factor. Data: c pc val."""
from __future__ import annotations

import numpy as np
import pandas as pd

from seed_pools.ops import COUNT, SUMIF


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    val = panel["value"].unstack("secid")
    pc = c.shift(1)
    return SUMIF(np.abs(c / pc - 1) / val, c < pc, 20) / COUNT(c < pc, 20)
