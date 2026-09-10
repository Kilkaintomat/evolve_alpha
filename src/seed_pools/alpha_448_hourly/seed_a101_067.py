"""Alpha#67 (Kakushadze 2016): ((rank((high - ts_min(high, 2.14593)))^rank(correlation(IndNeutralize(vwap, IndClass.sector), IndNeutralize(adv20, IndClass.subindustry), 6.02936))) * -1).

Data: high, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MIN, TS_CORR, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    adv20 = TS_MEAN(val, 200)
    t1 = RANK(h - TS_MIN(h, 20))
    corr = TS_CORR(INDNEUTRALIZE(vw, sec), INDNEUTRALIZE(adv20, sec), 60)
    return (t1 ** RANK(corr)) * -1.0
