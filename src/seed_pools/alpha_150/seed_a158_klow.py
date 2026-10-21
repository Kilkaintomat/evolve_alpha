"""Alpha158 KLOW: lower shadow, the lesser of open and close minus low over open. qlib Alpha158DL.get_feature_config() feature; length of the lower wick below the body. Data: open, low, close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (LESS(o, c) - lo) / o  # итоговый признак Alpha158 (wide begin x secid)
