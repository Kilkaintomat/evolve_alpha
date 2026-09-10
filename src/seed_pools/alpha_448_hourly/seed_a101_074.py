"""Alpha#74 (Kakushadze 2016): ((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correlation(rank(((high * 0.0261661) + (vwap * (1 - 0.0261661)))), rank(volume), 11.4791))) * -1).

Data: close, high, volume, vwap, value (adv30).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv30 = TS_MEAN(val, 300)
    lhs = RANK(TS_CORR(c, TS_SUM(adv30, 370), 150))
    mix = h * 0.0261661 + vw * (1 - 0.0261661)
    rhs = RANK(TS_CORR(RANK(mix), RANK(v), 110))
    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция close/adv vs смеси high/vwap с объёмом
