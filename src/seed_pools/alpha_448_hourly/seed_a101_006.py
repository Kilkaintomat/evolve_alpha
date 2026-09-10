"""Alpha#6 (Kakushadze 2016): (-1 * correlation(open, volume, 10)).

Data: open, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return -1.0 * TS_CORR(o, v, 100)  # минус 10-дн. корреляция цены открытия и объёма
