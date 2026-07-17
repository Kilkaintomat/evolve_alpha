"""GTJA #13: Guotai-Junan Alpha191 factor. Data: h l vw."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    return (h * l) ** 0.5 - vw
