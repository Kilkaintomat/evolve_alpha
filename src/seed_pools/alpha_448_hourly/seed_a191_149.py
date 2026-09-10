"""GTJA #149 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). regressor is the IMOEX RETURN (bmret), as in the source formula BANCHMARKINDEXCLOSE/DELAY(BANCHMARKINDEXCLOSE,1)-1; GTJA #149 additionally conditions on down-benchmark days (needs index open/close direction), so this stays an unconditional 252-day market beta. Data: ret bmret."""
from __future__ import annotations

import pandas as pd

from helper import REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    bm = panel["imoex"].groupby(level="begin").first()
    bmret = bm.pct_change(fill_method=None)
    return REGBETA(ret, bmret, 2520)
