from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MIN,
    TS_MAX,
    TS_MEAN,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
    ABS,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price, turnover, vwap, and market returns into wide matrices
    raw_c = panel["close"].unstack("secid")
    raw_o = panel["open"].unstack("secid")
    raw_h = panel["high"].unstack("secid")
    raw_l = panel["low"].unstack("secid")
    raw_vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Multi-horizon channel bounds (100 bars ~ 10 days, 250 bars ~ 25 days)
    lo_100 = TS_MIN(raw_l, 100)
    hi_100 = TS_MAX(raw_h, 100)
    rsv_100 = (raw_c - lo_100) / (hi_100 - lo_100 + 1e-12)

    lo_250 = TS_MIN(raw_l, 250)
    hi_250 = TS_MAX(raw_h, 250)
    rsv_250 = (raw_c - lo_250) / (hi_250 - lo_250 + 1e-12)

    # Equal-weight multi-horizon channel composite
    composite_rsv = 0.5 * rsv_100 + 0.5 * rsv_250

    # Turnover conviction: ratio of short-term (10 bars) to medium-term (60 bars)
    to_ratio = TS_MEAN(turnover, 10) / (TS_MEAN(turnover, 60) + 1e-12)
    vol_weight = np.clip(to_ratio, 0.5, 2.0)

    # VWAP institutional pressure multiplier: price above VWAP indicates accumulation
    vwap_bias = np.clip((raw_c - raw_vwap) / (raw_c + 1e-12) * 50.0, -0.5, 0.5)

    # Centered RSV scaled by volume intensity and VWAP confirmation
    conviction_rsv = (composite_rsv - 0.5 + vwap_bias) * vol_weight

    # Intraday shadow asymmetry logic to detect directional intraday push
    pc = SHIFT(raw_c, 10)
    po = SHIFT(raw_o, 10)
    pl = SHIFT(raw_l, 10)

    num = 16.0 * (raw_c - pc + (raw_c - raw_o) * 0.5 + pc - po)
    hl_diff = ABS(raw_h - pl)
    po_diff = ABS(pc - po) * 0.25
    lp_diff = ABS(raw_l - pc)
    hp_diff = ABS(raw_h - pc)

    base_den = hl_diff + po_diff
    alt_den1 = lp_diff + hp_diff * 0.5 + po_diff
    alt_den2 = hp_diff + lp_diff * 0.5 + po_diff

    cond1 = (lp_diff > hl_diff) & (lp_diff > hp_diff)
    den = base_den.where(~cond1, alt_den1)
    cond2 = (hp_diff > lp_diff) & (hp_diff > hl_diff)
    den = den.where(~cond2, alt_den2).replace(0.0, np.nan)

    # Continuous directional asymmetry
    asym = (hp_diff - lp_diff) / (hp_diff + lp_diff + 1e-6)
    intraday_signal = (num / den) * asym

    # Systematic beta estimation over trailing 250 bars
    beta = REGBETA(ret, mkt_ret, 250)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = SHIFT(beta, 1).mul(mkt_drift, axis=0)

    # Blend components cross-sectionally: multi-scale breakout + intraday pressure - market bias
    composite = RANK(conviction_rsv) + 0.4 * RANK(intraday_signal) - 0.5 * RANK(mkt_bias)

    # Final cross-sectional ranking smoothed by 8-bar EMA for minimal turnover churn
    return EMA(RANK(composite), 8)