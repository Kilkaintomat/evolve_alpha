"""Alpha#28 (Kakushadze 2016): scale(((correlation(adv20, low, 5) + ((high + low) / 2)) - close)).

Data: close, high, low, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import SCALE, TS_MEAN, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    return SCALE(TS_CORR(adv20, lo, 50) + (h + lo) / 2 - c)  # масштабированное отклонение середины диапазона от close
