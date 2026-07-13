"""Seed #3 (A. Momentum): 12-7 'echo' momentum (Novy-Marx 2012).

The predictive power sits in the intermediate past return (months 12..7), not the recent one:
momentum behaves like an echo. Long names strong 7-12 months ago. Medium-slow decay.
Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")    # скорректированные цены (даты x бумаги)
    echo = px.shift(126) / px.shift(252) - 1.0  # доходность в окне 12..7 месяцев назад («эхо»)
    return RANK(echo)                           # ранг по сечению: выше — сильнее эхо-импульс
