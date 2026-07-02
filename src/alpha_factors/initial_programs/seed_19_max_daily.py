"""Seed #19 (I. Lottery): MAX daily return (Bali-Cakici-Whitelaw 2011).

The largest single-day gain over the last month predicts LOW returns: investors overpay for
lottery-like names. In the long-only book this keeps recent one-day rockets out of the top.
Fast decay. Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MAX


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")   # дневные доходности (даты x бумаги)
    mx = TS_MAX(ret, 21)                  # максимальный дневной выстрел за месяц («лотерейность»)
    return -RANK(mx)                      # минус ранг: скучные бумаги наверху, лотерейные внизу
