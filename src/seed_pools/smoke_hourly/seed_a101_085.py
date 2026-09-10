"""Alpha#85 (Kakushadze 2016): (rank(correlation(((high * 0.876703) + (close * (1 - 0.876703))), adv30, 9.61331))^rank(correlation(Ts_Rank(((high + low) / 2), 3.70596), Ts_Rank(volume, 10.1595), 7.11408))).

Data: close, high, low, volume, value (adv30).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv30 = TS_MEAN(val, 300)
    mix = h * 0.876703 + c * (1 - 0.876703)
    base = RANK(TS_CORR(mix, adv30, 90))
    expo = RANK(TS_CORR(TS_RANK((h + lo) / 2, 30), TS_RANK(v, 100), 70))
    return base ** expo  # степенная комбинация корреляций смеси high/close с оборотом
