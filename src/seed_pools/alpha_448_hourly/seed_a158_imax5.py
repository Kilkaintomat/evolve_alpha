"""Alpha158 IMAX5: position of the highest high inside the 5-bar window over 5. qlib Alpha158DL.get_feature_config() feature; Aroon-style recency of the high. Data: high."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    return IMAX(h, 50) / 5  # итоговый признак Alpha158 (wide begin x secid)
