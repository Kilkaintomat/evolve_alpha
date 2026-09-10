"""Alpha158 MAX20: highest high over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; upper channel level normalised. Data: high, close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_MAX(h, 200) / c  # итоговый признак Alpha158 (wide begin x secid)
