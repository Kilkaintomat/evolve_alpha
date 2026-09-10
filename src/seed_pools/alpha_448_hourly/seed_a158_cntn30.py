"""Alpha158 CNTN30: share of down days over the past 30 bars. qlib Alpha158DL.get_feature_config() feature; fraction of falling closes. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    dn = (c < SHIFT(c, 10)).astype(float)  # индикатор дня падения
    return TS_MEAN(dn, 300)  # итоговый признак Alpha158 (wide begin x secid)
