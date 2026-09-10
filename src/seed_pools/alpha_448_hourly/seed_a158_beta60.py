"""Alpha158 BETA60: slope of close on the time ramp over 60 bars, over close. qlib Alpha158DL.get_feature_config() feature; trend speed per bar with the price unit removed. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import SLOPE_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return SLOPE_T(c, 600) / c  # итоговый признак Alpha158 (wide begin x secid)
