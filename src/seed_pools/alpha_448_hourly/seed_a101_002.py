"""Alpha#2 (Kakushadze 2016): (-1 * correlation(rank(delta(log(volume), 2)), rank(((close - open) / open)), 6)).

Data: open, close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    a = RANK(DELTA(LOG(v), 20))  # ранг 2-дн. изменения лог-объёма
    b = RANK((c - o) / o)  # ранг внутридневной доходности
    return -1.0 * TS_CORR(a, b, 60)  # минус 6-дн. корреляция рангов объёма и доходности
