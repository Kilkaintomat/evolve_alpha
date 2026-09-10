"""Alpha#17 (Kakushadze 2016): (((-1 * rank(ts_rank(close, 10))) * rank(delta(delta(close, 1), 1))) * rank(ts_rank((volume / adv20), 5))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    p1 = -1.0 * RANK(TS_RANK(c, 100))  # минус позиция close за 10 дней
    p2 = RANK(DELTA(DELTA(c, 10), 10))  # ранг второй разности close
    p3 = RANK(TS_RANK(v / adv20, 50))  # ранг всплеска относительного объёма
    return p1 * p2 * p3  # комбо позиции close, ускорения цены и всплеска объёма
