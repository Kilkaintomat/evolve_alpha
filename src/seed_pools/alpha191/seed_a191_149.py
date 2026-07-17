"""GTJA #149 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). GTJA #149 conditions the beta on down-benchmark days (needs index open/close direction); approximated as an unconditional 252-day IMOEX market beta. Data: ret bm."""
from __future__ import annotations

import pandas as pd

from helper import REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change()
    bm = panel["imoex"].groupby(level="begin").first()
    return REGBETA(ret, bm, 252)
