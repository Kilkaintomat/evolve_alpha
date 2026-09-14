from __future__ import annotations

import numpy as np
import pandas as pd
from helper import *


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack standard price series into wide (time x secid) matrices
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")

    # 10-bar lag corresponding to 1 trading day on the MOEX hourly schedule (10 bars/day)
    pc = SHIFT(c, 10)
    po = SHIFT(o, 10)
    pl = SHIFT(l, 10)

    # Numerator: directional price displacement over past day plus intraday thrust
    num = 16.0 * (c - pc + 0.5 * (c - o) + pc - po)

    # Price movement ranges relative to lagged close/open for adaptive denominator
    hl_diff = ABS(h - pl)
    po_diff = 0.25 * ABS(pc - po)
    lp_diff = ABS(l - pc)
    hp_diff = ABS(h - pc)

    # Base and alternative denominators measuring dynamic volatility expansion
    tr1 = hl_diff + po_diff
    tr2 = lp_diff + 0.5 * hp_diff + po_diff
    tr3 = hp_diff + 0.5 * lp_diff + po_diff

    cond1 = (lp_diff > hl_diff) & (lp_diff > hp_diff)
    cond2 = (hp_diff > lp_diff) & (hp_diff > hl_diff)

    den = tr1.where(~cond1, tr2).where(~cond2, tr3)
    # Regularize denominator floor to prevent division instability in consolidation
    den = den.replace(0.0, np.nan) + 1e-7

    # Replaced harmful binary truncation with continuous signed directional expansion
    directional_asymmetry = (hp_diff - lp_diff) / (hp_diff + lp_diff + 1e-7)

    # Normalized directional displacement scaled by relative asymmetry
    raw_signal = (num / den) * (1.0 + directional_asymmetry)

    # Smooth temporal noise with EMA over 8 bars to stabilize factor and lower turnover penalty
    smoothed_signal = EMA(raw_signal, 8)

    # Cross-sectional rank per bar to map cleanly into dollar-neutral portfolio weights
    return RANK(smoothed_signal)