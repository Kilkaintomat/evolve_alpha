"""Alpha158 STD30: standard deviation of close over 30 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; realised volatility of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_STD(c, 300) / c  # итоговый признак Alpha158 (wide begin x secid)
