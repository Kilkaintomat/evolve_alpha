"""Alpha158 VSTD20: volume standard deviation over 20 bars, over the latest volume. qlib Alpha158DL.get_feature_config() feature; volume volatility normalised. Data: volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return TS_STD(v, 200) / (v + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
