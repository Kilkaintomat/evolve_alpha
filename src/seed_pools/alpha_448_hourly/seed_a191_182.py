"""GTJA #182 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index up/down (BANCHMARKINDEXCLOSE vs BANCHMARKINDEXOPEN) needs the index open which MOEX lacks; approximated on IMOEX as bm > SHIFT(bm, 1) / bm < SHIFT(bm, 1). Data: c o bm."""
from __future__ import annotations

import pandas as pd

from helper import SHIFT
from seed_pools.ops import COUNT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    bm = panel["imoex"].groupby(level="begin").first()
    return COUNT(((c > o).mul((bm > SHIFT(bm, 10)).astype(float), axis=0) + (c < o).mul((bm < SHIFT(bm, 10)).astype(float), axis=0)) > 0, 200) / 20
