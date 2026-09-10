"""Alpha#58 (Kakushadze 2016): (-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(vwap, IndClass.sector), volume, 3.92795), 7.89291), 5.50322)).

Data: volume, vwap. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR, DECAYLINEAR, TS_RANK
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    corr = TS_CORR(INDNEUTRALIZE(vw, sec), v, 50)  # floor(3.93)=3 -> 5 (TS_CORR min obs)
    return -1.0 * TS_RANK(DECAYLINEAR(corr, 70), 50)
