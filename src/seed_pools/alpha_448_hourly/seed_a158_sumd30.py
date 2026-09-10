"""Alpha158 SUMD30: gain minus loss over the absolute total move across 30 bars. qlib Alpha158DL.get_feature_config() feature; RSI-style net ratio. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    dc = c - SHIFT(c, 10)                 # дневное приращение close
    return (TS_SUM(GREATER(dc, 0.0), 300) - TS_SUM(GREATER(-dc, 0.0), 300)) / (TS_SUM(dc.abs(), 300) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
