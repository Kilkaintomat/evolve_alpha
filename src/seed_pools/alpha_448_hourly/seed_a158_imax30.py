"""Alpha158 IMAX30: position of the highest high inside the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    return IMAX(h, 300) / 30  # итоговый признак Alpha158 (wide begin x secid)
