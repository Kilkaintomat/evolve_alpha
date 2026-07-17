"""Alpha#33 (Kakushadze 2016): rank((-1 * ((1 - (open / close))^1))).

Data: open, close.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    c = panel["close"].unstack("secid")  # цены закрытия
    return RANK(-1.0 * ((1.0 - o / c) ** 1))  # ранг обратного гэпа открытие/закрытие
