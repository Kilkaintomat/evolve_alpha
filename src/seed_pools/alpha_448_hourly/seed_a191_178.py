"""GTJA #178: Guotai-Junan Alpha191 factor. Data: c pc v."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    pc = c.shift(10)
    return (c - pc) / pc * v
