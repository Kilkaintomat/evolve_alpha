"""Seed #5 (A. Momentum): vol-scaled time-series trend (Moskowitz-Ooi-Pedersen 2012).

Each name is judged against its own zero: the trailing-year mean return scaled by its own
volatility (a Sharpe-like trend). A calm steady uptrend outranks an equally sized noisy one,
which also suits the Calmar objective. Long steady uptrends. Slow decay. Data: ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")            # дневные доходности (даты x бумаги)
    trend = TS_MEAN(ret, 252) / TS_STD(ret, 252)   # средняя доходность за год на её волатильность (свой Sharpe)
    return RANK(trend)                             # ранг по сечению: выше — ровнее и сильнее тренд
