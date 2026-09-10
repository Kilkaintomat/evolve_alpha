"""Alpha158 IMXD10: signed gap between the high and low positions in the 10-bar window over 10. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import IMAX, IMIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (IMAX(h, 100) - IMIN(lo, 100)) / 10  # итоговый признак Alpha158 (wide begin x secid)
