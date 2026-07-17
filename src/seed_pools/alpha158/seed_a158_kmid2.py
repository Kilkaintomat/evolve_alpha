"""Alpha158 KMID2: body over range, close minus open over high minus low. qlib Alpha158DL.get_feature_config() feature; where the close sits inside the day range. Data: open, high, low, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (c - o) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
