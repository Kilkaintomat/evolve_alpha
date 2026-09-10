"""Alpha158 IMXD60: signed gap between the high and low positions in the 60-bar window over 60. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX, IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (IMAX(h, 600) - IMIN(lo, 600)) / 60  # итоговый признак Alpha158 (wide begin x secid)
