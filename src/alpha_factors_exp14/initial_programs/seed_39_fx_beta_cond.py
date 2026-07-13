"""Seed #39 (N. Macro, experimental): FX-beta conditioned on the ruble trend.

MOEX splits into exporters (gain when the ruble weakens) and domestics (gain when it
strengthens); currency risk is priced but time-varying (Saleem-Vaihekoski 2007, Anatolyev
2008), so a static FX-beta rank is unstable. Conditioning on the realized USD/RUB trend flips
the tilt with the regime: exporters while the ruble weakens, domestics while it strengthens.
Data: ret, usdrub.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, REGBETA, SIGN, TS_MEAN, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")                    # дневные доходности бумаг
    usd = panel["usdrub"].groupby(level="begin").first()   # курс USD/RUB (уровень)
    usd_ret = usd / SHIFT(usd, 1) - 1.0                    # дневное изменение курса
    fx_beta = REGBETA(ret, usd_ret, 63)                    # квартальная бета бумаги к рублю (экспортёрность)
    regime = SIGN(TS_MEAN(usd_ret, 21))                    # режим: рубль слабеет (+1) или крепнет (-1)
    return RANK(fx_beta.mul(regime, axis=0))               # ранг беты, повернутой режимом: нужный лагерь — наверху
