"""Seed #14 (G. Low risk): betting against beta, fast window (Frazzini-Pedersen 2014).

Leverage-constrained investors overpay for high-beta names, so high beta earns low alpha.
The rank converter reduces BAB to a beta sort, so this seed uses a FAST quarterly beta to
occupy a different niche than the slow #13. Long low fast-beta. Data: ret + mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import ZSCORE, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    beta_q = REGBETA(ret, mkt, 63)                         # быстрая квартальная бета
    return -ZSCORE(beta_q)                                 # минус z-score по сечению: низкая бета — наверху
