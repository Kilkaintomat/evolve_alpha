"""Alpha#79 (Kakushadze 2016): (rank(delta(IndNeutralize(((close * 0.60733) + (open * (1 - 0.60733))), IndClass.sector), 1.23438)) < rank(correlation(Ts_Rank(vwap, 3.60973), Ts_Rank(adv150, 9.18637), 14.6644))).

Data: close, open, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR, TS_RANK, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.60733 + o * (1 - 0.60733)
    t1 = RANK(DELTA(INDNEUTRALIZE(mix, sec), 10))
    t2 = RANK(TS_CORR(TS_RANK(vw, 30), TS_RANK(TS_MEAN(val, 1500), 90), 140))
    out = (t1 < t2).astype(float)
    return out.where(t1.notna() & t2.notna())
