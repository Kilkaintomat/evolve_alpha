"""GTJA #166: Guotai-Junan Alpha191 factor. GTJA #166 is a rolling return-skewness; realised with the standard sample-skewness cube numerator over 20 bars. Data: ret."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    return -20 * (19 ** 1.5) * TS_SUM((ret - TS_MEAN(ret, 200)) ** 3, 200) / (19 * 18 * TS_SUM((ret - TS_MEAN(ret, 200)) ** 2, 200) ** 1.5)
