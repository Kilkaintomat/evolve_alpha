"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import COUNT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    bm = panel["imoex"].groupby(level="begin").first()
    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)
