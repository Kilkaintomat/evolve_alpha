"""Alpha#40 (Kakushadze 2016): ((-1 * rank(stddev(high, 10))) * correlation(high, volume, 10)).

Data: high, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return (-1.0 * RANK(TS_STD(h, 100))) * TS_CORR(h, v, 100)  # минус ранг волатильности high × корреляция high/volume
