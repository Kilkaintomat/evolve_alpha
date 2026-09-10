"""Alpha158 RSV20: where the close sits in the 20-bar high-low channel, in [0, 1]. qlib Alpha158DL.get_feature_config() feature; stochastic channel position. Data: high, low, close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (c - TS_MIN(lo, 200)) / (TS_MAX(h, 200) - TS_MIN(lo, 200) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
