"""Alpha#89 (Kakushadze 2016): (Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.967285))), adv10, 6.94279), 5.51607), 3.79744) - Ts_Rank(decay_linear(delta(IndNeutralize(vwap, IndClass.industry), 3.48158), 10.1466), 15.3012)).

Data: low, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, DELTA
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mix = lo * 0.967285 + lo * (1 - 0.967285)
    t1 = TS_RANK(DECAYLINEAR(TS_CORR(mix, TS_MEAN(val, 100), 60), 50), 30)
    t2 = TS_RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(vw, sec), 30), 100), 150)
    return t1 - t2
