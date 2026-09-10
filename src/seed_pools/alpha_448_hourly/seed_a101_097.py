"""Alpha#97 (Kakushadze 2016): ((rank(decay_linear(delta(IndNeutralize(((low * 0.721001) + (vwap * (1 - 0.721001))), IndClass.industry), 3.3705), 20.4523)) - Ts_Rank(decay_linear(Ts_Rank(correlation(Ts_Rank(low, 7.87871), Ts_Rank(adv60, 17.255), 4.97547), 18.5925), 15.7152), 6.71659)) * -1).

Data: low, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_RANK, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = lo * 0.721001 + vw * (1 - 0.721001)
    t1 = RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(mix, sec), 30), 200))
    corr = TS_CORR(TS_RANK(lo, 70), TS_RANK(TS_MEAN(val, 600), 170), 50)  # corr floor(4.98)=4 -> 5
    t2 = TS_RANK(DECAYLINEAR(TS_RANK(corr, 180), 150), 60)
    return (t1 - t2) * -1.0
