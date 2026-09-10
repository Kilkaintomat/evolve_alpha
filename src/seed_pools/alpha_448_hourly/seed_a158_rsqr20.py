"""Alpha158 RSQR20: R-squared of close on the time ramp over 20 bars. qlib Alpha158DL.get_feature_config() feature; how linear the trend is over the window. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import RSQUARE_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return RSQUARE_T(c, 200)  # итоговый признак Alpha158 (wide begin x secid)
