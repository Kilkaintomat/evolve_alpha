"""Alpha#21 (Kakushadze 2016): ((((sum(close, 8) / 8) + stddev(close, 8)) < (sum(close, 2) / 2)) ? (-1 * 1) : (((sum(close, 2) / 2) < ((sum(close, 8) / 8) - stddev(close, 8))) ? 1 : (((1 < (volume / adv20)) || ((volume / adv20) == 1)) ? 1 : (-1 * 1)))).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_STD, TS_SUM


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний оборот
    ma8 = TS_SUM(c, 80) / 8  # 8-дн. среднее close
    sd8 = TS_STD(c, 80)  # 8-дн. волатильность close
    ma2 = TS_SUM(c, 20) / 2  # 2-дн. среднее close
    vr = v / adv20  # относительный объём
    c1 = (ma8 + sd8) < ma2  # верх канала пробит вверх
    c2 = ma2 < (ma8 - sd8)  # низ канала пробит вниз
    c3 = (1.0 < vr) | (vr == 1)  # объём не ниже среднего
    inner2 = _ite(c3, 1.0, -1.0)
    inner1 = _ite(c2, 1.0, inner2)
    return _ite(c1, -1.0, inner1)  # контртрендовый сигнал по каналу среднее±σ и всплеску объёма
