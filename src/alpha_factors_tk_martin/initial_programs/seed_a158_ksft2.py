"""Alpha158 KSFT2: shift over range, twice close minus high minus low over high minus low. qlib Alpha158DL.get_feature_config() feature; close-to-midpoint normalised by the day range. Data: high, low, close."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (2 * c - h - lo) / (h - lo + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)
