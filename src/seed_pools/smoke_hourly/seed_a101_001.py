"""Alpha#1 (Kakushadze 2016): (rank(Ts_ArgMax(SignedPower(((returns < 0) ? stddev(returns, 20) : close), 2.), 5)) - 0.5).

Data: close (returns=close.pct_change()).
Source: arXiv:1601.00991 Appendix A. returns = close.pct_change().
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_STD, TS_ARGMAX
from seed_pools.ops import SIGNEDPOWER


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    r = c.pct_change(fill_method=None)  # доходность close-to-close (без forward-fill)
    base = _ite(r < 0, TS_STD(r, 200), c)  # при r<0 берём 20-дн. волатильность, иначе close
    sp = SIGNEDPOWER(base, 2.0)  # знаковая степень 2
    return RANK(5 - TS_ARGMAX(sp, 50)) - 0.5  # WorldQuant ts_argmax = индекс максимума от старшего бара (окно - «баров назад»); ранг за 5 дней, центр на 0
