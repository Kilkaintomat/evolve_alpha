"""Alpha158 OPEN0: opening price over close. qlib Alpha158DL.get_feature_config() feature; raw open level relative to the latest close. Data: open, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    c = panel["close"].unstack("secid")   # цены закрытия
    return o / c  # итоговый признак Alpha158 (wide begin x secid)
