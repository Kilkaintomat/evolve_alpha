"""Alpha#91 (Kakushadze 2016): ((Ts_Rank(decay_linear(decay_linear(correlation(IndNeutralize(close, IndClass.industry), volume, 9.74928), 16.398), 3.83219), 4.8667) - rank(decay_linear(correlation(vwap, adv30, 4.01303), 2.6809))) * -1).

Data: close, volume, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, TS_RANK, DECAYLINEAR, RANK, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    corr = TS_CORR(INDNEUTRALIZE(c, sec), v, 90)
    t1 = TS_RANK(DECAYLINEAR(DECAYLINEAR(corr, 160), 30), 40)
    t2 = RANK(DECAYLINEAR(TS_CORR(vw, TS_MEAN(val, 300), 50), 20))  # corr floor(4.01)=4 -> 5
    return (t1 - t2) * -1.0
