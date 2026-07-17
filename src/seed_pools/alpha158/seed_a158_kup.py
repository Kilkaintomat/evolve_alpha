"""Alpha158 KUP: upper shadow, high minus the greater of open and close over open. qlib Alpha158DL.get_feature_config() feature; length of the upper wick above the body. Data: open, high, close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (h - GREATER(o, c)) / o  # итоговый признак Alpha158 (wide begin x secid)
