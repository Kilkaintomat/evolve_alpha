"""Seed #55 (E. Lead-lag): SLOW market echo in laggard names (smoothed #46).

Same mechanism as seed #46 (Lo-MacKinlay 1990: high lag-beta names catch up to the market
with a delay), but the raw echo flips sign with every market day and turns the book over
~250x/yr — untradable under the ТЗ t+1 fill. Here the catch-up pressure is accumulated:
lag-beta times the DECAYLINEAR-smoothed recent market path, so the ranking follows the
slow component of the echo the book can actually monetize. Data: ret, mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, SHIFT, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    lag_beta = REGBETA(ret, SHIFT(mkt, 1), 120)            # бета к ВЧЕРАШНЕМУ рынку: мера запаздывания
    echo = lag_beta.mul(mkt, axis=0)                       # сегодняшний ход рынка дойдёт до отстающих
    return RANK(DECAYLINEAR(echo, 15))                     # накопленное за ~3 недели давление догоняния
