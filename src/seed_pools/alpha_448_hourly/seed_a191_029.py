"""GTJA #29: Guotai-Junan Alpha191 factor. Data: c v."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (c - SHIFT(c, 60)) / SHIFT(c, 60) * v
