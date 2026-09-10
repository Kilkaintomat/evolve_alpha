"""Alpha158 IMIN30: position of the lowest low inside the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the low. Data: low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")   # минимумы дня
    return IMIN(lo, 300) / 30  # итоговый признак Alpha158 (wide begin x secid)
