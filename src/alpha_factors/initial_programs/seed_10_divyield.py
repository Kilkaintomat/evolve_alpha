"""Seed #10 (C. Value): dividend yield (Litzenberger-Ramaswamy 1979).

High trailing dividend yield has historically carried higher returns; on MOEX dividends are a
strong local driver of demand. Long high yield. Slow decay.
Data: div_yield (rolling 252-bar sum of daily dividend/close, split-safe).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    dy = panel["div_yield"].unstack("secid")   # трейлинг-дивдоходность за год (посчитана в панели)
    return RANK(dy)                            # ранг по сечению: выше — щедрее дивиденды к цене
