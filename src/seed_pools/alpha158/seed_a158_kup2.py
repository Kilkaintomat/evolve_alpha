"""Alpha158 KUP2: upper shadow over range. qlib Alpha158DL.get_feature_config() feature; upper wick normalised by the day range. Data: open, high, low, close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (h - GREATER(o, c)) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
