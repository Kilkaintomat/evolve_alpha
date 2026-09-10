"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import COUNT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    bm = panel["imoex"].groupby(level="begin").first()
    return COUNT((c > o).mul((bm < SHIFT(bm, 10)).astype(float), axis=0) > 0, 500).div((bm < SHIFT(bm, 10)).astype(float).rolling(500, min_periods=100).sum(), axis=0)
