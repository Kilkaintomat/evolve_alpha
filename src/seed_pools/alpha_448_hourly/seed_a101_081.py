"""Alpha#81 (Kakushadze 2016): ((rank(Log(product(rank((rank(correlation(vwap, sum(adv10, 49.6054), 8.47743))^4)), 14.9655))) < rank(correlation(rank(vwap), rank(volume), 5.07914))) * -1).

Data: volume, vwap, value (adv10).
Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_SUM, TS_CORR, LOG
from seed_pools.ops import PRODUCT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
    adv10 = TS_MEAN(val, 100)
    inner = RANK(TS_CORR(vw, TS_SUM(adv10, 490), 80)) ** 4
    lhs = RANK(LOG(PRODUCT(RANK(inner), 140)))  # floor(14.97)=14
    rhs = RANK(TS_CORR(RANK(vw), RANK(v), 50))
    return (lhs < rhs).astype(float) * -1.0  # минус булев по логарифму произведения рангов корреляции
