"""Alpha#45 (Kakushadze 2016): (-1 * ((rank((sum(delay(close, 5), 20) / 20)) * correlation(close, volume, 2)) * rank(correlation(sum(close, 5), sum(close, 20), 2)))).

Data: close, volume.
Source: arXiv:1601.00991 Appendix A.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_SUM, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")  # цены закрытия
    v = panel["volume"].unstack("secid")  # объёмы в штуках
    p1 = RANK(TS_SUM(SHIFT(c, 5), 20) / 20)  # ранг среднего лаг-close
    cv2 = c.rolling(2, min_periods=2).corr(v, pairwise=False)  # 2-дн. корр. close/volume (окно<5)
    s5 = TS_SUM(c, 5)
    s20 = TS_SUM(c, 20)
    ccorr2 = s5.rolling(2, min_periods=2).corr(s20, pairwise=False)  # 2-дн. корр. сумм (окно<5)
    return (-1.0 * (p1 * cv2 * RANK(ccorr2))).replace([float("inf"), float("-inf")], float("nan"))  # undefined ratios abstain
