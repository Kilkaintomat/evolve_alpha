"""Seed #8 (B. Reversal): long-term reversal (De Bondt-Thaler 1985).

Multi-year winners and losers reverse as sustained overreaction unwinds. Signal: the return
from ~24 to ~13 months ago, sign flipped (long-run losers score high). The 2-year formation
keeps coverage above the validity gate on the ragged panel. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)
    lt = px.shift(273) / px.shift(504) - 1.0   # доходность в окне 24..13 месяцев назад
    return -RANK(lt)                           # минус ранг: долгосрочные лузеры наверху (ставка на разворот)
