"""Seed #28 (H. Attention): high-volume return premium (Gervais-Kaniel-Mingelgrin 2001).

A short burst of unusually high volume raises visibility and the name appreciates over the
following weeks. This is a transient volume SHOCK, distinct from the persistent turnover
level of seed #16 (opposite sign there). Long high abnormal volume. Fast-medium decay.
Data: volume.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    vol = panel["volume"].unstack("secid")          # дневные объёмы в штуках
    surge = TS_MEAN(vol, 5) / TS_MEAN(vol, 49)      # всплеск: неделя к двум месяцам
    return RANK(surge)                              # ранг: свежий приток внимания — наверху
