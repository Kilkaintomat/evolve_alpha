"""GTJA #55: Guotai-Junan Alpha191 factor. Data: c o h l pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 10)) / (np.abs(h - SHIFT(l, 10)) + np.abs(pc - SHIFT(o, 10)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 10))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 10)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 10)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 10)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 200)
