from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    ABS,
    EMA,
    RANK,
    REGBETA,
    SHIFT,
    TS_MAX,
    TS_MEAN,
    TS_MIN,
    TS_STD,
    TS_SUM,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price matrices (begin x secid)
    c = panel["adj_close"].unstack("secid")
    raw_c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # 10-bar lag corresponds to 1 full trading day (10 hourly bars) on MOEX
    pc = SHIFT(c, 10)
    po = SHIFT(o, 10)
    raw_pc = SHIFT(raw_c, 10)

    # Directional price displacement over 1 day plus intraday bar move
    num = 16.0 * (c - pc + 0.5 * (c - o) + (raw_pc - po))

    # True-range components measuring day-over-day price expansion
    tr1 = ABS(h - SHIFT(l, 10)) + 0.25 * ABS(raw_pc - po)
    tr2 = ABS(l - raw_pc) + 0.5 * ABS(h - raw_pc) + 0.25 * ABS(raw_pc - po)
    tr3 = ABS(h - raw_pc) + 0.5 * ABS(l - raw_pc) + 0.25 * ABS(raw_pc - po)

    cond1 = (ABS(l - raw_pc) > ABS(h - SHIFT(l, 10))) & (ABS(l - raw_pc) > ABS(h - raw_pc))
    cond2 = (ABS(h - raw_pc) > ABS(l - raw_pc)) & (ABS(h - raw_pc) > ABS(h - SHIFT(l, 10)))
    den = tr1.where(~cond1, tr2).where(~cond2, tr3) + 1e-7

    # Continuous directional asymmetry ratio replacing binary filter
    asym = (ABS(h - raw_pc) - ABS(l - raw_pc)) / (ABS(h - raw_pc) + ABS(l - raw_pc) + 1e-7)
    norm_disp = (num / den) * asym

    # Multi-horizon channel breakout position (20 bars = 2 days, 60 bars = 6 days)
    lo_20 = TS_MIN(l, 20)
    hi_20 = TS_MAX(h, 20)
    rsv_20 = (raw_c - lo_20) / (hi_20 - lo_20 + 1e-12)

    lo_60 = TS_MIN(l, 60)
    hi_60 = TS_MAX(h, 60)
    rsv_60 = (raw_c - lo_60) / (hi_60 - lo_60 + 1e-12)
    channel_score = 0.5 * rsv_20 + 0.5 * rsv_60

    # Idiosyncratic return over 10-bar horizon residualized against market beta
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    lagged_beta = SHIFT(beta_mkt, 1)
    mkt_10 = TS_SUM(mkt_ret, 10)
    idio_ret_10 = (c - pc) / (pc + 1e-7) - lagged_beta.mul(mkt_10, axis=0)

    # Normalize displacement by trailing return volatility to balance cross-section
    ret_vol = TS_STD(ret, 20) + 1e-6
    scaled_disp = norm_disp / ret_vol

    # Trailing 30-bar return momentum for style de-correlation
    stock_mom = TS_MEAN(ret, 30)

    # Cross-sectional blend
    composite_signal = (
        0.40 * RANK(scaled_disp)
        + 0.35 * RANK(idio_ret_10)
        + 0.25 * RANK(channel_score)
        - 0.15 * RANK(stock_mom)
    )

    # 7-bar exponential moving average to achieve low turnover and high persistence
    return EMA(RANK(composite_signal), 7)