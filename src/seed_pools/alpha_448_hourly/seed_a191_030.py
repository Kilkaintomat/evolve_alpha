"""GTJA #30 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). GTJA #30 regresses stock return on the Fama-French MKT/SMB/HML factors; MOEX has no SMB/HML, so we approximate with a single-factor market-model residual on the IMOEX RETURN (bmret, not the index level). Data: ret bmret."""
from __future__ import annotations

import pandas as pd

from helper import REGBETA
from seed_pools.ops import WMA_CN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    ret = c.pct_change(fill_method=None)
    bm = panel["imoex"].groupby(level="begin").first()
    bmret = bm.pct_change(fill_method=None)
    return WMA_CN((ret - REGBETA(ret, bmret, 600).mul(bmret, axis=0)) ** 2, 200)
