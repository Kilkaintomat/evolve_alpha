"""Alpha#69 (Kakushadze 2016): ((rank(ts_max(delta(IndNeutralize(vwap, IndClass.industry), 2.72412), 4.79344))^Ts_Rank(correlation(((close * 0.490655) + (vwap * (1 - 0.490655))), adv20, 4.92416), 9.0615)) * -1).

Data: close, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX, DELTA, TS_RANK, TS_CORR, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(TS_MAX(DELTA(INDNEUTRALIZE(vw, sec), 20), 40))
    mix = c * 0.490655 + vw * (1 - 0.490655)
    t2 = TS_RANK(TS_CORR(mix, TS_MEAN(val, 200), 50), 90)  # corr floor(4.92)=4 -> 5
    return (t1 ** t2) * -1.0
