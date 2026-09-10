"""Alpha158 CNTP20: share of up days over the past 20 bars. qlib Alpha158DL.get_feature_config() feature; fraction of rising closes. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    up = (c > SHIFT(c, 10)).astype(float)  # индикатор дня роста
    return TS_MEAN(up, 200)  # итоговый признак Alpha158 (wide begin x secid)
