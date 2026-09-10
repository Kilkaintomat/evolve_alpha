"""Alpha#13 (Kakushadze 2016): (-1 * rank(covariance(rank(close), rank(volume), 5))).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK
from seed_pools.ops import COVARIANCE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    return -1.0 * RANK(COVARIANCE(RANK(c), RANK(v), 50))  # минус ранг 5-дн. ковариации рангов close и объёма
