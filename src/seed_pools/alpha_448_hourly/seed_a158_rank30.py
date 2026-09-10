"""Alpha158 RANK30: percentile of the current close within its trailing 30 bars. qlib Alpha158DL.get_feature_config() feature; time-series rank of the price level. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return TS_RANK(c, 300)  # итоговый признак Alpha158 (wide begin x secid)
