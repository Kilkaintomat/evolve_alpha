from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MIN,
    TS_MAX,
    TS_MEAN,
    TS_STD,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
    SIGN,
    DELTA,
    LOG,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack continuous returns and raw trade prices across the liquid universe
    c = panel["adj_close"].unstack("secid")
    raw_c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    brent = panel["brent"].unstack("secid")
    usdrub = panel["usdrub"].unstack("secid")

    # Multi-horizon channel ranges on raw prices: 20 bars (2d), 60 bars (6d), 200 bars (20d)
    # Raw highs and lows avoid dividend drop discontinuities in channel support/resistance levels
    lo_20 = TS_MIN(lo, 20)
    hi_20 = TS_MAX(h, 20)
    rsv_20 = (raw_c - lo_20) / (hi_20 - lo_20 + 1e-12)

    lo_60 = TS_MIN(lo, 60)
    hi_60 = TS_MAX(h, 60)
    rsv_60 = (raw_c - lo_60) / (hi_60 - lo_60 + 1e-12)

    lo_200 = TS_MIN(lo, 200)
    hi_200 = TS_MAX(h, 200)
    rsv_200 = (raw_c - lo_200) / (hi_200 - lo_200 + 1e-12)

    # Multi-horizon blended channel positioning balancing intermediate swing and structural trend
    blended_rsv = 0.30 * rsv_20 + 0.40 * rsv_60 + 0.30 * rsv_200

    # Order flow volume intensity: short-term (10 bars) relative to baseline (50 bars)
    to_base = TS_MEAN(turnover, 50) + 1e-12
    to_ratio = np.clip(TS_MEAN(turnover, 10) / to_base, 0.5, 2.0)

    # VWAP microstructural absorption: intra-bar execution position
    bar_range = h - lo + 1e-12
    vwap_loc = (vwap - lo) / bar_range
    vwap_loc_smooth = TS_MEAN(vwap_loc, 5)

    # Directional order flow confirmation via signed adjusted price changes
    signed_to_flow = TS_MEAN(SIGN(DELTA(c, 1)) * turnover, 10) / to_base
    flow_mod = np.clip(1.0 + 0.20 * np.tanh(signed_to_flow), 0.80, 1.20)

    # VWAP accumulation multiplier: rewards volume concentrated above bar midpoint
    absorption_mult = np.clip(1.0 + 0.25 * (vwap_loc_smooth - 0.5) * to_ratio, 0.70, 1.30)

    # Centered breakout conviction scaled by signed order flow and microstructural absorption
    conviction = (blended_rsv - 0.5) * flow_mod * absorption_mult

    # Trailing normalized range volatility proxy smoothed over 20 bars
    # Normalizes across high and low beta stocks without penalizing clean directional trends
    norm_range = (h - lo) / (raw_c + 1e-12)
    range_vol = TS_MEAN(norm_range, 20) + 1e-5
    vol_scaled_conviction = conviction / range_vol

    # Trailing 250-bar market beta estimation and systematic market drift neutralization
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = SHIFT(beta_mkt, 1).mul(mkt_drift, axis=0)

    # Commodity risk neutralization: Brent crude oil return beta and drift
    brent_ret = LOG(brent / (SHIFT(brent, 1) + 1e-12))
    beta_brent = REGBETA(ret, brent_ret, 250)
    brent_drift = TS_MEAN(brent_ret, 20)
    brent_bias = SHIFT(beta_brent, 1).mul(brent_drift, axis=0)

    # Currency FX risk neutralization: USD/RUB return beta and drift
    rub_ret = LOG(usdrub / (SHIFT(usdrub, 1) + 1e-12))
    beta_rub = REGBETA(ret, rub_ret, 250)
    rub_drift = TS_MEAN(rub_ret, 20)
    rub_bias = SHIFT(beta_rub, 1).mul(rub_drift, axis=0)

    # Residual idiosyncratic momentum drift (10 bars) to capture quiet post-breakout continuation
    idio_ret = ret.sub(SHIFT(beta_mkt, 1).mul(mkt_ret, axis=0))
    idio_drift = TS_MEAN(idio_ret, 10)

    # Trailing 30-bar return momentum anchor to dampen raw momentum style crowding
    stock_mom = TS_MEAN(ret, 30)

    # Cross-sectional composite alpha: high conviction + idio drift - macro drifts - stock momentum
    composite_signal = (
        RANK(vol_scaled_conviction)
        + 0.15 * RANK(idio_drift)
        - 0.35 * RANK(mkt_bias)
        - 0.12 * RANK(brent_bias)
        - 0.10 * RANK(rub_bias)
        - 0.20 * RANK(stock_mom)
    )

    # 7-bar exponential moving average to optimize the trade-off between rank persistence and low B2 turnover
    return EMA(RANK(composite_signal), 7)