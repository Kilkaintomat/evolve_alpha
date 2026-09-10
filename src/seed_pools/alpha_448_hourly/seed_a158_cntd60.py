"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    up = (c > SHIFT(c, 10)).astype(float)  # дни роста
    dn = (c < SHIFT(c, 10)).astype(float)  # дни падения
    return TS_MEAN(up, 600) - TS_MEAN(dn, 600)  # итоговый признак Alpha158 (wide begin x secid)
