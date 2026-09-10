"""Alpha#100 (Kakushadze 2016): (0 - (1 * (((1.5 * scale(indneutralize(indneutralize(rank(((((close - low) - (high - close)) / (high - low)) * volume)), IndClass.subindustry), IndClass.subindustry))) - scale(indneutralize((correlation(close, rank(adv20), 5) - rank(ts_argmin(close, 30))), IndClass.subindustry))) * (volume / adv20)))).

Data: close, high, low, volume, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import SCALE, TS_MEAN, TS_CORR, RANK, TS_ARGMIN
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    val = panel["value"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    mfv = (((c - lo) - (h - c)) / (h - lo)) * v
    term1 = 1.5 * SCALE(INDNEUTRALIZE(INDNEUTRALIZE(RANK(mfv), sec), sec))
    adv20 = TS_MEAN(val, 200)
    inner = TS_CORR(c, RANK(adv20), 50) - RANK(30 - TS_ARGMIN(c, 300))  # WorldQuant ts_argmin = индекс минимума от старшего бара
    term2 = SCALE(INDNEUTRALIZE(inner, sec))
    return -1.0 * ((term1 - term2) * (v / adv20))
