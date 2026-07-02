"""Seed #47 (N. Macro, experimental): oil-beta conditioned on the Brent trend.

The oil twin of #39: MOEX oil-and-gas names load on Brent, and the commodity-beta premium is
regime-dependent (Boons-De Roon-Szymanowska document sign flips), so the beta is conditioned
on realized oil momentum: long high-oil-beta names while Brent rallies, low-beta domestics
while it slides. Data: ret, brent.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, SIGN, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    brent = panel["brent"].groupby(level="begin").first()  # цена Brent (уровень)
    oil_ret = brent / SHIFT(brent, 1) - 1.0                # дневное изменение нефти
    oil_beta = REGBETA(ret, oil_ret, 63)                   # квартальная бета бумаги к нефти
    regime = SIGN(TS_MEAN(oil_ret, 21))                    # режим: нефть растёт (+1) или падает (-1)
    return RANK(oil_beta.mul(regime, axis=0))              # ранг повернутой беты: нужный лагерь — наверху
