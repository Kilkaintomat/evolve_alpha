"""Alpha#76 (Kakushadze 2016): (max(rank(decay_linear(delta(vwap, 1.24383), 11.8259)), Ts_Rank(decay_linear(Ts_Rank(correlation(IndNeutralize(low, IndClass.sector), adv81, 8.14941), 19.569), 17.1543), 19.383)) * -1).

Data: low, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_MEAN, TS_RANK
from seed_pools.ops import INDNEUTRALIZE, GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(vw, 10), 110))
    corr = TS_CORR(INDNEUTRALIZE(lo, sec), TS_MEAN(val, 810), 80)
    t2 = TS_RANK(DECAYLINEAR(TS_RANK(corr, 190), 170), 190)
    return GREATER(t1, t2) * -1.0
