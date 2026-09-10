"""Alpha#48 (Kakushadze 2016): (indneutralize(((correlation(delta(close, 1), delta(delay(close, 1), 1), 250) * delta(close, 1)) / close), IndClass.subindustry) / sum(((delta(close, 1) / delay(close, 1))^2), 250)).

Data: close. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import DELTA, SHIFT, TS_CORR, TS_SUM
from seed_pools.ops import INDNEUTRALIZE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    sec = panel["sector"].unstack("secid")
    dc1 = DELTA(c, 10)
    corr = TS_CORR(dc1, DELTA(SHIFT(c, 10), 10), 2500)
    num = INDNEUTRALIZE((corr * dc1) / c, sec)
    den = TS_SUM((dc1 / SHIFT(c, 10)) ** 2, 2500)
    return num / den
