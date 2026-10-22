"""Alpha158 HIGH0: high over close. qlib Alpha158DL.get_feature_config() feature; raw high level relative to the latest close. Data: high, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return h / c  # итоговый признак Alpha158 (wide begin x secid)
