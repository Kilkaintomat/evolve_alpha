"""Alpha#80 (Kakushadze 2016): ((rank(Sign(delta(IndNeutralize(((open * 0.868128) + (high * (1 - 0.868128))), IndClass.industry), 4.04545)))^Ts_Rank(correlation(high, adv10, 5.11456), 5.53756)) * -1).

Data: open, high, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, DELTA, TS_RANK, TS_CORR, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = o * 0.868128 + h * (1 - 0.868128)
    t1 = RANK(SIGN(DELTA(INDNEUTRALIZE(mix, sec), 40)))
    t2 = TS_RANK(TS_CORR(h, TS_MEAN(val, 100), 50), 50)
    return (t1 ** t2) * -1.0
