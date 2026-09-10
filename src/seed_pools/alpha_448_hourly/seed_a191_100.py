"""GTJA #100: Guotai-Junan Alpha191 factor. Data: v."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    return TS_STD(v, 200)
