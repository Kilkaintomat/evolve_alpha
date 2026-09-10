"""Alpha#4 (Kakushadze 2016): (-1 * Ts_Rank(rank(low), 9)).

Data: low.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    lo = panel["low"].unstack("secid")  # внутридневные минимумы
    return -1.0 * TS_RANK(RANK(lo), 90)  # минус 9-дн. ts_rank ранга минимума (реверсал)
