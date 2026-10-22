"""Alpha#3 (Kakushadze 2016): (-1 * correlation(rank(open), rank(volume), 10)).

Data: open, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")  # цены открытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return (-1.0 * TS_CORR(RANK(o), RANK(v), 10)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
