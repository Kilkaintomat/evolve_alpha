"""GTJA #54: Guotai-Junan Alpha191 factor. GTJA #54 STD(ABS(CLOSE-OPEN)) has no explicit window in the report; we use a trailing 10-bar STD to keep the operator causal. Data: c o."""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    return -1 * RANK(TS_STD(np.abs(c - o), 100) + (c - o) + TS_CORR(c, o, 100))
