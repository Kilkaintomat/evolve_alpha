"""Alpha#47 (Kakushadze 2016): ((((rank((1 / close)) * volume) / adv20) * ((high * rank((high - close))) / (sum(high, 5) / 5))) - rank((vwap - delay(vwap, 5)))).

Data: close, high, volume, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    part = ((RANK(1.0 / c) * v) / adv20) * ((h * RANK(h - c)) / (TS_SUM(h, 50) / 5))
    return part - RANK(vw - SHIFT(vw, 50))  # дешевизна+объём и позиция к high минус ранг 5-дн. изменения vwap
