"""GTJA #112: Guotai-Junan Alpha191 factor. Data: c pc."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(10)
    return (TS_SUM((c - pc).where(c > pc, 0.0), 120) - TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 120)) / (TS_SUM((c - pc).where(c > pc, 0.0), 120) + TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 120)) * 100
