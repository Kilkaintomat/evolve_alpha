"""Seed #54 (G. Path quality): shallow trailing drawdown (Goldberg-Mouti 2022).

Sorting stocks by (predicted) maximum drawdown produces a MONOTONIC Calmar improvement across
deciles (0.58 -> 1.36) and an 8.8pp return spread in the original study; the seed uses the
trailing realized drawdown depth as the causal proxy. Pure defense: unlike #51 (own Calmar =
return over drawdown) this ranks by the drawdown alone, so it stays uncorrelated with the
return numerator. Long shallow-drawdown names. Slow decay. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены
    peak = TS_MAX(px, 252)                     # бегущий годовой максимум
    dd = 1.0 - px / peak                       # текущая глубина просадки от пика
    mdd = TS_MAX(dd, 252)                      # худшая просадка за трейлинг-год
    return -RANK(mdd)                          # минус ранг: неглубокие ямы — наверху (защита Calmar)
