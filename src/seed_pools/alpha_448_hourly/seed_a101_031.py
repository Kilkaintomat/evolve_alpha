"""Alpha#31 (Kakushadze 2016): ((rank(rank(rank(decay_linear((-1 * rank(rank(delta(close, 10)))), 10)))) + rank((-1 * delta(close, 3)))) + sign(scale(correlation(adv20, low, 12)))).

Data: close, low, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SCALE, TS_MEAN, DELTA, DECAYLINEAR, TS_CORR, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    p1 = RANK(RANK(RANK(DECAYLINEAR(-1.0 * RANK(RANK(DELTA(c, 100))), 100))))  # сглаженный 10-дн. реверсал
    p2 = RANK(-1.0 * DELTA(c, 30))  # короткий реверсал
    p3 = SIGN(SCALE(TS_CORR(adv20, lo, 120)))  # знак связи оборота и low
    return p1 + p2 + p3  # сумма сглаженного реверсала, короткого реверсала и знака корреляции
