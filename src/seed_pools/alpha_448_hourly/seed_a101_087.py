"""Alpha#87 (Kakushadze 2016): (max(rank(decay_linear(delta(((close * 0.369701) + (vwap * (1 - 0.369701))), 1.91233), 2.65461)), Ts_Rank(decay_linear(abs(correlation(IndNeutralize(adv81, IndClass.industry), close, 13.4132)), 4.89768), 14.4535)) * -1).

Data: close, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_MEAN, TS_RANK
from seed_pools.ops import INDNEUTRALIZE, GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = c * 0.369701 + vw * (1 - 0.369701)
    t1 = RANK(DECAYLINEAR(DELTA(mix, 10), 20))
    corr = TS_CORR(INDNEUTRALIZE(TS_MEAN(val, 810), sec), c, 130)
    t2 = TS_RANK(DECAYLINEAR(corr.abs(), 40), 140)
    return GREATER(t1, t2) * -1.0
