"""Alpha158 IMXD20: signed gap between the high and low positions in the 20-bar window over 20. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX, IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (IMAX(h, 200) - IMIN(lo, 200)) / 20  # итоговый признак Alpha158 (wide begin x secid)
