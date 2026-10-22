"""Alpha#22 (Kakushadze 2016): (-1 * (delta(correlation(high, volume, 5), 5) * rank(stddev(close, 20)))).

Data: close, high, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, DELTA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return (-1.0 * (DELTA(TS_CORR(h, v, 5), 5) * RANK(TS_STD(c, 20)))).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
