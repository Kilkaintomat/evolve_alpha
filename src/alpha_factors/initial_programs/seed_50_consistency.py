"""Seed #50 (A. Momentum): sign-only consistency momentum (Grinblatt-Moskowitz 2004; Qlib CNTD).

The share of up days minus down days over six months: a magnitude-free momentum that rewards
names grinding up day after day and ignores the size of the moves. Low correlation to
return-magnitude momentum (#1), naturally stable ranking (low churn) and smooth-path names
suit the Calmar objective. Long consistent gainers. Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")     # дневные доходности
    cons = TS_MEAN(SIGN(ret), 126)          # доля зелёных минус красных дней за полгода
    return RANK(cons)                       # ранг: методично растущие — наверху
