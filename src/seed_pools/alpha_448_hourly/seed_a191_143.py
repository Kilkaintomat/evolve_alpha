"""GTJA #143: Guotai-Junan Alpha191 factor. GTJA #143 is SELF-recursive (path-dependent); realised as the causal cumulative product of up-day returns. Data: c pc."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    pc = c.shift(10)
    return (1 + ((c - pc) / pc).where(c > pc, 0.0)).cumprod()
