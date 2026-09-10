"""Alpha158 VSUMD30: volume rise minus drop over the absolute total volume move across 30 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI net ratio. Data: volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    dv = v - SHIFT(v, 10)                 # дневное приращение объёма
    return (TS_SUM(GREATER(dv, 0.0), 300) - TS_SUM(GREATER(-dv, 0.0), 300)) / (TS_SUM(dv.abs(), 300) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
