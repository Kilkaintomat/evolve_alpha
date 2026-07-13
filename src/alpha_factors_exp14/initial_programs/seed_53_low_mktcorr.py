"""Seed #53 (G. Low risk): betting against correlation (Asness-Frazzini-Gormsen-Pedersen 2020).

Isolates the comovement component of the low-risk anomaly: names weakly correlated with the
index are systematically underpriced (leverage-constrained investors prefer high-beta
comovers). Distinct from the beta LEVEL (#13: beta = corr x vol ratio; this strips the vol
part) and naturally slow-moving. Caveat: on MOEX low index-correlation partially proxies
non-energy sectors. Long low correlation. Data: ret, mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    corr = CORR(ret, mkt, 252)                             # годовая корреляция бумаги с рынком
    return -RANK(corr)                                     # минус ранг: слабо связанные с индексом — наверху
