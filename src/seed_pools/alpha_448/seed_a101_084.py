"""Alpha#84 (Kakushadze 2016): SignedPower(Ts_Rank((vwap - ts_max(vwap, 15.3217)), 20.7127), delta(close, 4.96796)).

Data: close, vwap.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_RANK, DELTA
from seed_pools.ops import SIGNEDPOWER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    base = TS_RANK(vw - TS_MAX(vw, 15), 20)  # floor(15.32)=15, floor(20.71)=20
    expo = DELTA(c, 4)  # floor(4.97)=4
    return (SIGNEDPOWER(base, expo)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
