"""Alpha158 KLEN: candle range, high minus low over open. qlib Alpha158DL.get_feature_config() feature; total daily amplitude normalised by the opening level. Data: open, high, low."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (h - lo) / o  # итоговый признак Alpha158 (wide begin x secid)
