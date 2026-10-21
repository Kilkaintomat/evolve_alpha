"""Alpha#30 (Kakushadze 2016): (((1.0 - rank(((sign((close - delay(close, 1))) + sign((delay(close, 1) - delay(close, 2)))) + sign((delay(close, 2) - delay(close, 3)))))) * sum(volume, 5)) / sum(volume, 20)).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    s = SIGN(c - SHIFT(c, 1)) + SIGN(SHIFT(c, 1) - SHIFT(c, 2)) + SIGN(SHIFT(c, 2) - SHIFT(c, 3))  # сумма знаков 3 дней
    return ((1.0 - RANK(s)) * TS_SUM(v, 5)) / TS_SUM(v, 20)  # обратный трёхдневный momentum, взвешенный относительным объёмом
