"""Alpha158 VWAP0: vwap over close. qlib Alpha158DL.get_feature_config() feature; volume-weighted average price relative to the latest close. Data: vwap, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    c = panel["close"].unstack("secid")   # цены закрытия
    return vw / c  # итоговый признак Alpha158 (wide begin x secid)
