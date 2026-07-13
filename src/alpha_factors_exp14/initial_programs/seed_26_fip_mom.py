"""Seed #26 (A. Momentum): frog-in-the-pan momentum (Da-Gurun-Warachka 2014).

Momentum is far stronger when the price path is continuous (many small same-sign days) than
when the same return arrived in a few jumps. Information discreteness
ID = sign(mom) * (%down days - %up days); low ID = continuous path. The interaction
(rank(mom) - 0.5) * rank(-ID) reproduces the paper's double sort: continuous winners top the
ranking, jumpy names shrink toward the middle. Slow decay. Data: adj_close, ret.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, SIGN, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")               # скорректированные цены
    ret = panel["ret"].unstack("secid")                    # дневные доходности
    mom = px.shift(21) / px.shift(252) - 1.0               # импульс 12-1
    neg = TS_MEAN((ret < 0).astype(float), 231).shift(21)  # доля красных дней в окне формирования
    pos = TS_MEAN((ret > 0).astype(float), 231).shift(21)  # доля зелёных дней там же
    info_disc = SIGN(mom) * (neg - pos)                    # дискретность: скачками (высокая) или плавно (низкая)
    return (RANK(mom) - 0.5) * RANK(-info_disc)            # импульс, усиленный плавностью пути
