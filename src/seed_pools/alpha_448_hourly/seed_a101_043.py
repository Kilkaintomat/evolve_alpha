"""Alpha#43 (Kakushadze 2016): (ts_rank((volume / adv20), 20) * ts_rank((-1 * delta(close, 7)), 8)).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    return TS_RANK(v / adv20, 200) * TS_RANK(-1.0 * DELTA(c, 70), 80)  # всплеск относительного объёма × реверсал 7-дн. импульса
