"""Alpha#93 (Kakushadze 2016): (Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.industry), adv81, 17.4193), 19.848), 7.54455) / rank(decay_linear(delta(((close * 0.524434) + (vwap * (1 - 0.524434))), 2.77377), 16.2664))).

Data: close, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, RANK, DELTA
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = TS_RANK(DECAYLINEAR(TS_CORR(INDNEUTRALIZE(vw, sec), TS_MEAN(val, 810), 170), 190), 70)
    mix = c * 0.524434 + vw * (1 - 0.524434)
    t2 = RANK(DECAYLINEAR(DELTA(mix, 20), 160))
    return t1 / t2
