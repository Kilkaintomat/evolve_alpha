"""Seed #2 (A. Momentum): 6-1 intermediate momentum.

The same continuation effect over a shorter 6-month formation window (minus the last month):
more responsive, but noisier. Long recent winners. Medium-slow decay. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)
    mom = px.shift(21) / px.shift(126) - 1.0   # доходность за полгода, без последнего месяца
    return RANK(mom)                           # кросс-секционный ранг: выше — сильнее импульс
