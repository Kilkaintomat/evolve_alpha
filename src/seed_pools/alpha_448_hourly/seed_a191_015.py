"""GTJA #15: Guotai-Junan Alpha191 factor. Data: o pc."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    pc = c.shift(10)
    return o / pc - 1
