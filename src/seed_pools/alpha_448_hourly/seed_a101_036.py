"""Alpha#36 (Kakushadze 2016): (((((2.21 * rank(correlation((close - open), delay(volume, 1), 15))) + (0.7 * rank((open - close)))) + (0.73 * rank(Ts_Rank(delay((-1 * returns), 6), 5)))) + rank(abs(correlation(vwap, adv20, 6)))) + (0.6 * rank((((sum(close, 200) / 200) - open) * (close - open))))).

Data: open, close, volume, vwap, value (adv20).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change(). adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_RANK, SHIFT, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    t1 = 2.21 * RANK(TS_CORR(c - o, SHIFT(v, 10), 150))
    t2 = 0.7 * RANK(o - c)
    t3 = 0.73 * RANK(TS_RANK(SHIFT(-1.0 * r, 60), 50))
    t4 = RANK(np.abs(TS_CORR(vw, adv20, 60)))
    t5 = 0.6 * RANK((TS_SUM(c, 2000) / 200 - o) * (c - o))
    return t1 + t2 + t3 + t4 + t5  # многофакторная взвешенная сумма (импульс/реверсал/объём)
