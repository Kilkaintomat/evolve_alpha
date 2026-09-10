"""Alpha#82 (Kakushadze 2016): (min(rank(decay_linear(delta(open, 1.46063), 14.8717)), Ts_Rank(decay_linear(correlation(IndNeutralize(volume, IndClass.sector), ((open * 0.634196) + (open * (1 - 0.634196))), 17.4842), 6.92131), 13.4283)) * -1).

Data: open, volume. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DECAYLINEAR, DELTA, TS_CORR, TS_RANK
from seed_pools.ops import INDNEUTRALIZE, LESS


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")
    v = panel["volume"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    t1 = RANK(DECAYLINEAR(DELTA(o, 10), 140))
    mix = o * 0.634196 + o * (1 - 0.634196)
    corr = TS_CORR(INDNEUTRALIZE(v, sec), mix, 170)
    t2 = TS_RANK(DECAYLINEAR(corr, 60), 130)
    return LESS(t1, t2) * -1.0
