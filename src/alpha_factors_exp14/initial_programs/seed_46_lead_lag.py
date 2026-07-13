"""Seed #46 (E. Lead-lag): market echo in laggard names (Lo-MacKinlay 1990).

Some names systematically react to the market with a one-day delay (thin attention, slower
institutional flow). Their rolling beta to the LAGGED market return measures that delay;
multiplied by today's market move it predicts tomorrow's catch-up: after an up day, laggards
with high lag-beta rank high. Fast decay, regime-flipping by construction.
Data: ret, mkt_ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX
    lag_beta = REGBETA(ret, SHIFT(mkt, 1), 120)            # бета к ВЧЕРАШНЕМУ рынку: мера запаздывания бумаги
    echo = lag_beta.mul(mkt, axis=0)                       # сегодняшний ход рынка «дойдёт» до отстающих завтра
    return RANK(echo)                                      # ранг: кому ещё предстоит догнать рынок — наверху
