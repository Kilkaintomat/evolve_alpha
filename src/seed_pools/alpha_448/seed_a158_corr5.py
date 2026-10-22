"""Alpha158 CORR5: correlation of close with log volume over 5 bars. qlib Alpha158DL.get_feature_config() feature; price-volume co-movement. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return (TS_CORR(c, LOG(v + 1), 5)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
