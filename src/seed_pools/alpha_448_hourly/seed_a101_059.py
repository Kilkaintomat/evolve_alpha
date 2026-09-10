"""Alpha#59 (Kakushadze 2016): (-1 * Ts_Rank(decay_linear(correlation(IndNeutralize(((vwap * 0.728317) + (vwap * (1 - 0.728317))), IndClass.industry), volume, 4.25197), 16.2289), 8.19648)).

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
    mix = vw * 0.728317 + vw * (1 - 0.728317)
    corr = TS_CORR(INDNEUTRALIZE(mix, sec), v, 50)  # floor(4.25)=4 -> 5 (TS_CORR min obs)
    return -1.0 * TS_RANK(DECAYLINEAR(corr, 160), 80)
