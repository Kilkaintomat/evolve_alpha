"""Alpha158 RESI30: residual of close on the time ramp at the current bar over 30 bars, over close. qlib Alpha158DL.get_feature_config() feature; deviation from the fitted trend. Data: close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import RESI_T


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")   # цены закрытия
    return RESI_T(c, 300) / c  # итоговый признак Alpha158 (wide begin x secid)
