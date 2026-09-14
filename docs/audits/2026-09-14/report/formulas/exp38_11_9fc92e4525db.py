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
    SIGN,
    DELTA,
    LOG,
    ABS,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack price and trading volume variables across liquid names
    raw_c = panel["close"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    brent = panel["brent"].unstack("secid")
    usdrub = panel["usdrub"].unstack("secid")

    # Multi-horizon channel boundaries on raw prices to track true structural resistance/support
    lo_20 = TS_MIN(lo, 20)
    hi_20 = TS_MAX(h, 20)
    rsv_20 = (raw_c - lo_20) / (hi_20 - lo_20 + 1e-12)

    lo_60 = TS_MIN(lo, 60)
    hi_60 = TS_MAX(h, 60)
    rsv_60 = (raw_c - lo_60) / (hi_60 - lo_60 + 1e-12)

    lo_200 = TS_MIN(lo, 200)
    hi_200 = TS_MAX(h, 200)
    rsv_200 = (raw_c - lo_200) / (hi_200 - lo_200 + 1e-12)

    # Multi-scale channel position: balance fast breakout with intermediate and structural trend
    blended_rsv = 0.25 * rsv_20 + 0.45 * rsv_60 + 0.30 * rsv_200

    # Directional price displacement over 1 full trading day (10 bars) with intraday shape
    pc = SHIFT(c, 10)
    po = SHIFT(o, 10)
    raw_pc = SHIFT(raw_c, 10)
    num_disp = 16.0 * (c - pc + 0.5 * (c - o) + (raw_pc - po))
    tr_disp = ABS(h - raw_pc) + ABS(lo - raw_pc) + 1e-7
    norm_disp = num_disp / tr_disp

    # Turnover intensity: 10-bar turnover relative to trailing 50-bar baseline
    to_base = TS_MEAN(turnover, 50) + 1e-12
    to_ratio = np.clip(TS_MEAN(turnover, 10) / to_base, 0.6, 2.0)

    # VWAP microstructural absorption within the intraday range
    bar_range = h - lo + 1e-12
    vwap_loc = (vwap - lo) / bar_range
    vwap_loc_smooth = TS_MEAN(vwap_loc, 5)
    vwap_mult = np.clip(1.0 + 0.25 * (vwap_loc_smooth - 0.5) * to_ratio, 0.75, 1.25)

    # Signed order flow modulation from adjusted price delta
    signed_flow = TS_MEAN(SIGN(DELTA(c, 1)) * turnover, 10) / to_base
    flow_mod = np.clip(1.0 + 0.20 * np.tanh(signed_flow), 0.80, 1.20)

    # Normalize displacement and channel conviction by normalized bar range volatility
    norm_range_vol = TS_MEAN(bar_range / (raw_c + 1e-12), 20) + 1e-5
    conviction = ((blended_rsv - 0.5) * flow_mod * vwap_mult) / norm_range_vol
    scaled_disp = (norm_disp * to_ratio) / norm_range_vol

    # Systematic market beta and drift hedging (250-bar estimation, 20-bar holding drift)
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = SHIFT(beta_mkt, 1).mul(mkt_drift, axis=0)

    # Systematic Brent crude oil factor drift neutralization
    brent_ret = LOG(brent / (SHIFT(brent, 1) + 1e-12))
    beta_brent = REGBETA(ret, brent_ret, 250)
    brent_drift = TS_MEAN(brent_ret, 20)
    brent_bias = SHIFT(beta_brent, 1).mul(brent_drift, axis=0)

    # USDRUB FX macro sensitivity neutralization
    rub_ret = LOG(usdrub / (SHIFT(usdrub, 1) + 1e-12))
    beta_rub = REGBETA(ret, rub_ret, 250)
    rub_drift = TS_MEAN(rub_ret, 20)
    rub_bias = SHIFT(beta_rub, 1).mul(rub_drift, axis=0)

    # Style momentum anchor (30 bars) and short-term reversal (10 bars) controls
    stock_mom = TS_MEAN(ret, 30)
    stock_rev = TS_MEAN(ret, 10)

    # Balanced multi-factor ranking synthesis
    composite_signal = (
        0.55 * RANK(conviction)
        + 0.45 * RANK(scaled_disp)
        - 0.20 * RANK(mkt_bias)
        - 0.08 * RANK(brent_bias)
        - 0.08 * RANK(rub_bias)
        - 0.20 * RANK(stock_mom)
        - 0.10 * RANK(stock_rev)
    )

    # 8-bar exponential moving average to achieve low turnover (<160) and high rank stability
    return EMA(RANK(composite_signal), 8)