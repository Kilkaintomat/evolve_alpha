"""Alpha#26 (Kakushadze 2016): (-1 * ts_max(correlation(ts_rank(volume, 5), ts_rank(high, 5), 5), 3)).

Data: high, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_MAX, TS_RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return -1.0 * TS_MAX(TS_CORR(TS_RANK(v, 50), TS_RANK(h, 50), 50), 30)  # минус 3-дн. максимум корреляции ts_rank объёма и high
