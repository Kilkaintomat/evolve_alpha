"""Alpha#44 (Kakushadze 2016): (-1 * correlation(high, rank(volume), 5)).

Data: high, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    h = panel["high"].unstack("secid")  # внутридневные максимумы
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return (-1.0 * TS_CORR(h, RANK(v), 5)).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
