"""Alpha158 MA20: simple moving average of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_MEAN(c, 200) / c  # итоговый признак Alpha158 (wide begin x secid)
