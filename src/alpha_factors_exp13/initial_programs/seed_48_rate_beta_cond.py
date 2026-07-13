"""Seed #48 (N. Macro, experimental): rate-sensitivity conditioned on the RUONIA trend.

The key regime of 2023-2026: the overnight rate at 16-21% moves banks, leveraged and
long-duration names differently from cash-rich exporters. Each stock's beta to smoothed
RUONIA changes is conditioned on the rate trend: when rates FALL, rate-sensitive names rank
high (duration rally); when rates rise, rate-immune ones. RUONIA is a step series between CBR
meetings, so changes are sparse: the beta window is long and min_periods soft. Data: ret, ruonia.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, EMA, DELTA, SIGN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                     # дневные доходности бумаг
    rate = panel["ruonia"].groupby(level="begin").first()   # ставка RUONIA, % годовых (ступеньки)
    dr = DELTA(EMA(rate, 5), 5)                             # сглаженное недельное изменение ставки
    cov = ret.rolling(250, min_periods=125).cov(dr)         # ковариация бумаги с изменением ставки
    var = dr.rolling(250, min_periods=125).var()            # дисперсия изменений ставки
    rate_beta = cov.div(var, axis=0)                        # бета к ставке: отрицательная у «дюрационных» имён
    regime = SIGN(TS_MEAN(dr, 21))                          # режим: ставка растёт (+1) или падает (-1)
    return RANK(rate_beta.mul(regime, axis=0))              # при падении ставки чувствительные к ней бумаги — наверху
