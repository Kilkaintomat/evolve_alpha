"""Alpha158 IMIN20: position of the lowest low inside the 20-bar window over 20. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the low. Data: low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")   # минимумы дня
    return IMIN(lo, 200) / 20  # итоговый признак Alpha158 (wide begin x secid)
