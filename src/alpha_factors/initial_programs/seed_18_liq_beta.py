"""Seed #18 (H. Liquidity): market-liquidity beta (after Pastor-Stambaugh 2003).

Exposure to MARKET-WIDE liquidity shocks: the market illiquidity level is the cross-sectional
mean Amihud ratio; its smoothed weekly change (sign flipped so positive = liquidity improves)
is the liquidity factor; each name's rolling beta to that factor measures how much it suffers
when liquidity dries up. Liquidity-risk-exposed names must pay a premium. Long high liquidity
beta. Replaces the old signed-volume-correlation proxy, which earned nothing. Data: ret, value.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, EMA, DELTA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    value = panel["value"].unstack("secid")                # рублёвый оборот
    illiq = ret.abs() / value.where(value > 0)             # Amihud по бумаге
    mkt_illiq = np.log(illiq.mean(axis=1).where(lambda s: s > 0))  # лог средней неликвидности рынка за день
    liq_shock = -DELTA(EMA(mkt_illiq, 5), 5)               # сглаженное недельное изменение, знак: + = ликвиднее
    cov = ret.rolling(250, min_periods=125).cov(liq_shock)  # ковариация бумаги с ликвидностным шоком
    var = liq_shock.rolling(250, min_periods=125).var()     # дисперсия шока
    beta_liq = cov.div(var, axis=0)                        # бета к ликвидности рынка
    return RANK(beta_liq)                                  # ранг: выше бета — выше премия за ликвидностный риск
