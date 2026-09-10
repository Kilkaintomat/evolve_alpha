"""Alpha158 CORD30: correlation of the price ratio with the log volume ratio over 30 bars. qlib Alpha158DL.get_feature_config() feature; change-vs-change price-volume link. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, LOG, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    pr = c / SHIFT(c, 10)                # дневное отношение цен
    vr = LOG(v / SHIFT(v, 10) + 1)       # лог-отношение объёмов
    return TS_CORR(pr, vr, 300)  # итоговый признак Alpha158 (wide begin x secid)
