"""Alpha#7 (Kakushadze 2016): ((adv20 < volume) ? ((-1 * ts_rank(abs(delta(close, 7)), 60)) * sign(delta(close, 7))) : (-1 * 1)).

Data: close, volume, value (adv20).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from helper import TS_MEAN, TS_RANK, DELTA, SIGN


def _ite(cond, a, b):
    """Elementwise ternary cond ? a : b over aligned (begin x secid) frames."""
    return pd.DataFrame(np.where(cond.to_numpy(dtype=bool), a, b),
                        index=cond.index, columns=cond.columns)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv20 = TS_MEAN(val, 200)  # средний рублёвый оборот за 20 дней (adv20)
    tval = (-1.0 * TS_RANK(np.abs(DELTA(c, 70)), 600)) * SIGN(DELTA(c, 70))  # ветка при adv20<volume
    return _ite(adv20 < v, tval, -1.0)  # по знаку 7-дн. изменения close при высоком обороте, иначе -1
