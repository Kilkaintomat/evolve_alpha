"""Alpha158 MIN10: lowest low over 10 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower channel level normalised. Data: low, close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_MIN(lo, 100) / c  # итоговый признак Alpha158 (wide begin x secid)
