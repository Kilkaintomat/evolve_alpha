"""Seed #6 (A. Momentum): proximity to the 52-week high (George-Hwang 2004).

Price near its trailing one-year high predicts returns better than raw momentum: anchoring
makes investors slow to re-rate names at their highs, so they keep drifting. The long leg is
the documented strong side, which fits the long-only book. Slow decay. Data: adj_close.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")   # скорректированные цены (даты x бумаги)
    prox = px / TS_MAX(px, 252)                # доля от годового максимума: 1.0 — на самом хае
    return RANK(prox)                          # ранг по сечению: выше — ближе к 52-недельному максимуму
