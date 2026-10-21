"""Seed #45 (G. Low risk): volatility term structure (short vol over long vol).

The ratio of one-month to half-year volatility flags names whose risk has RECENTLY spiked:
elevated short-term vol marks an unresolved shock (news, forced flows) and predicts poor
risk-adjusted returns until it normalizes. Distinct from the vol LEVEL (#12/#44) and from
vol-of-vol (#34): this is the freshness of the shock. Long low ratio (already-calm names).
Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")     # дневные доходности
    term = TS_STD(ret, 21) / TS_STD(ret, 126)  # месячная вола к полугодовой: >1 — свежий шок
    return -RANK(term)                      # минус ранг: без свежих шоков — наверху
