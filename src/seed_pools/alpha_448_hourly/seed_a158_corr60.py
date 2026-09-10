"""Alpha158 CORR60: correlation of close with log volume over 60 bars. qlib Alpha158DL.get_feature_config() feature; price-volume co-movement. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return TS_CORR(c, LOG(v + 1), 600)  # итоговый признак Alpha158 (wide begin x secid)
