"""Alpha#63 (Kakushadze 2016): ((rank(decay_linear(delta(IndNeutralize(close, IndClass.industry), 2.25164), 8.22237)) - rank(decay_linear(correlation(((vwap * 0.318108) + (open * (1 - 0.318108))), sum(adv180, 37.2467), 13.557), 12.2883))) * -1).

Data: close, open, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_SUM, TS_MEAN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(c, sec), 20), 80))
    mix = vw * 0.318108 + o * (1 - 0.318108)
    corr = TS_CORR(mix, TS_SUM(TS_MEAN(val, 1800), 370), 130)
    t2 = RANK(DECAYLINEAR(corr, 120))
    return (t1 - t2) * -1.0
