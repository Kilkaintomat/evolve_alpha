"""Alpha158 ROC20: rate of change, close 20 bars ago over the latest close. qlib Alpha158DL.get_feature_config() feature; trailing price ratio, past-over-current per qlib. Data: close."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return SHIFT(c, 200) / c  # итоговый признак Alpha158 (wide begin x secid)
