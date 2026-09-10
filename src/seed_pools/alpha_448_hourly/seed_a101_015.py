"""Alpha#15 (Kakushadze 2016): (-1 * sum(rank(correlation(rank(high), rank(volume), 3)), 3)).

Data: high, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    rh = RANK(h)  # ранг максимума
    rv = RANK(v)  # ранг объёма
    corr3 = rh.rolling(30, min_periods=30).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
    return -1.0 * TS_SUM(RANK(corr3), 30)  # минус 3-дн. сумма рангов корреляции high и объёма
