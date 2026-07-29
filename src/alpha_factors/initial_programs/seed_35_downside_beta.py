"""Seed #35 (G. Risk asymmetry): downside-beta asymmetry (after Ang-Chen-Xing 2006).

Beta measured on down-market days minus the unconditional beta isolates the ASYMMETRY of
crash exposure from the plain beta level (#13 sorts the level; the raw long-high-downside-beta
premium tests inverted on MOEX, consistent with the local low-risk anomaly). Long names that
do NOT fall extra hard when the market falls: drawdown protection for the Calmar objective.
Data: ret, mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    down = mkt < 0                                         # маска дней падающего рынка
    ret_d = ret.where(down, other=float("nan"))            # доходности бумаг только в красные дни
    mkt_d = mkt.where(down)                                # рынок только в красные дни
    mkt_b = pd.DataFrame({c: mkt_d for c in ret.columns}, index=ret.index).where(ret_d.notna())
    cov = ret_d.rolling(250, min_periods=60).cov(mkt_b, pairwise=False)  # ковариация по красным дням, где бумага торговала
    var = mkt_b.rolling(250, min_periods=60).var()         # дисперсия рынка по ТЕМ ЖЕ барам, иначе бета смещена
    beta_down = cov / var                                  # даунсайд-бета (мягкий min_periods: красных дней вдвое меньше)
    beta_full = REGBETA(ret, mkt, 250)                     # обычная бета за тот же год
    return -RANK(beta_down - beta_full)                    # минус ранг асимметрии: кто не падает сверх беты — наверху
