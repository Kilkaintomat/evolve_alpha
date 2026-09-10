"""Alpha#39 (Kakushadze 2016): ((-1 * rank((delta(close, 7) * (1 - rank(decay_linear((volume / adv20), 9)))))) * (1 + rank(sum(returns, 250)))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change(). adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, DELTA, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    p1 = -1.0 * RANK(DELTA(c, 70) * (1.0 - RANK(DECAYLINEAR(v / adv20, 90))))
    p2 = 1.0 + RANK(TS_SUM(r, 2500))
    return p1 * p2  # реверсал 7-дн. импульса с поправкой на объём и годовую доходность
