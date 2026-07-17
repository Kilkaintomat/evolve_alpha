"""Alpha158 LOW0: low over close. qlib Alpha158DL.get_feature_config() feature; raw low level relative to the latest close. Data: low, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return lo / c  # итоговый признак Alpha158 (wide begin x secid)
