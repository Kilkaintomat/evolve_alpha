"""Alpha#12 (Kakushadze 2016): (sign(delta(volume, 1)) * (-1 * delta(close, 1))).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import DELTA, SIGN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return SIGN(DELTA(v, 10)) * (-1.0 * DELTA(c, 10))  # реверсал цены, включаемый знаком изменения объёма
