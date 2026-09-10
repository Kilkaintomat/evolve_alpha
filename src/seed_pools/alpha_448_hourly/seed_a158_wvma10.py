"""Alpha158 WVMA10: volume-weighted price-move volatility over 10 bars. qlib Alpha158DL.get_feature_config() feature; dispersion over mean of |price move| times volume. Data: close, volume."""
from __future__ import annotations

import pandas as pd

from helper import TS_STD, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    wv = (c / SHIFT(c, 10) - 1.0).abs() * v  # ход цены, взвешенный объёмом
    return TS_STD(wv, 100) / (TS_MEAN(wv, 100) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
