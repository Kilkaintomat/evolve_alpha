"""GTJA #181 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). GTJA #181 measures stock return dispersion against the benchmark; realised on IMOEX (bm) as the CSI300 substitute. Data: ret bm."""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    bm = panel["imoex"].groupby(level="begin").first()
    return TS_SUM((ret - TS_MEAN(ret, 200)).sub((bm - TS_MEAN(bm, 200)) ** 2, axis=0), 200).div(TS_SUM((bm - TS_MEAN(bm, 200)) ** 3, 200), axis=0)
