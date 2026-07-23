"""Alpha158 KSFT: shift, twice close minus high minus low over open. qlib Alpha158DL.get_feature_config() feature; close position versus the day midpoint. Data: open, high, low, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (2 * c - h - lo) / o  # итоговый признак Alpha158 (wide begin x secid)
