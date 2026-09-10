"""GTJA #186: Guotai-Junan Alpha191 factor. Data: h l c pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    pc = c.shift(10)
    return (TS_MEAN(np.abs(TS_SUM((SHIFT(l, 10) - l).where(((SHIFT(l, 10) - l) > 0) & ((SHIFT(l, 10) - l) > (h - SHIFT(h, 10))), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140) - TS_SUM((h - SHIFT(h, 10)).where(((h - SHIFT(h, 10)) > 0) & ((h - SHIFT(h, 10)) > (SHIFT(l, 10) - l)), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140)) / (TS_SUM((SHIFT(l, 10) - l).where(((SHIFT(l, 10) - l) > 0) & ((SHIFT(l, 10) - l) > (h - SHIFT(h, 10))), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140) + TS_SUM((h - SHIFT(h, 10)).where(((h - SHIFT(h, 10)) > 0) & ((h - SHIFT(h, 10)) > (SHIFT(l, 10) - l)), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140)) * 100, 60) + SHIFT(TS_MEAN(np.abs(TS_SUM((SHIFT(l, 10) - l).where(((SHIFT(l, 10) - l) > 0) & ((SHIFT(l, 10) - l) > (h - SHIFT(h, 10))), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140) - TS_SUM((h - SHIFT(h, 10)).where(((h - SHIFT(h, 10)) > 0) & ((h - SHIFT(h, 10)) > (SHIFT(l, 10) - l)), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140)) / (TS_SUM((SHIFT(l, 10) - l).where(((SHIFT(l, 10) - l) > 0) & ((SHIFT(l, 10) - l) > (h - SHIFT(h, 10))), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140) + TS_SUM((h - SHIFT(h, 10)).where(((h - SHIFT(h, 10)) > 0) & ((h - SHIFT(h, 10)) > (SHIFT(l, 10) - l)), 0.0), 140) * 100 / TS_SUM(GREATER(GREATER(h - l, np.abs(h - pc)), np.abs(l - pc)), 140)) * 100, 60), 60)) / 2
