"""Alpha#96 (Kakushadze 2016): (max(Ts_Rank(decay_linear(correlation(rank(vwap), rank(volume), 3.83878), 4.16783), 8.38151), Ts_Rank(decay_linear(Ts_ArgMax(correlation(Ts_Rank(close, 7.45404), Ts_Rank(adv60, 4.13242), 3.65459), 12.6556), 14.0365), 13.4143)) * -1).

Data: close, volume, vwap, value (adv60).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, TS_ARGMAX, DECAYLINEAR
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv60 = TS_MEAN(val, 600)
    rvw = RANK(vw)
    rv = RANK(v)
    corrA = rvw.rolling(30, min_periods=30).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
    a = TS_RANK(DECAYLINEAR(corrA, 40), 80)
    tc = TS_RANK(c, 70)
    ta = TS_RANK(adv60, 40)
    corrB = tc.rolling(30, min_periods=30).corr(ta, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
    b = TS_RANK(DECAYLINEAR(12 - TS_ARGMAX(corrB, 120), 140), 130)  # WorldQuant ts_argmax = индекс максимума от старшего бара
    return GREATER(a, b) * -1.0  # минус максимум сглаженных корреляций vwap/volume и close/adv
