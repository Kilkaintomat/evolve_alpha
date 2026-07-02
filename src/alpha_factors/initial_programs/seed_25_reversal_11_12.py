"""Seed #25 (B. Reversal): 11-12 month reversal, MOEX-specific (Teplova-Mikova 2016, HSE).

Direct evidence on Russian liquid stocks 2006-2014: alongside the classic <1-month reversal,
returns earned 11-12 months ago reverse. A local-market finding at a horizon no other
reversal seed covers. Long names weak in that window. Slow decay. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")     # скорректированные цены (даты x бумаги)
    win = px.shift(231) / px.shift(252) - 1.0    # доходность в окне 12..11 месяцев назад
    return -RANK(win)                            # минус ранг: кто рос год назад — вниз, ставка на разворот
