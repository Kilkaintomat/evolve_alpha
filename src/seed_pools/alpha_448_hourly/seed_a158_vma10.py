"""Alpha158 VMA10: volume moving average over 10 bars, over the latest volume. qlib Alpha158DL.get_feature_config() feature; volume trend normalised. Data: volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return TS_MEAN(v, 100) / (v + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
