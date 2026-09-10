"""Alpha158 QTLU30: 80th percentile of close over 30 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; upper quantile band of the price. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import QUANTILE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return QUANTILE(c, 300, 0.8) / c  # итоговый признак Alpha158 (wide begin x secid)
