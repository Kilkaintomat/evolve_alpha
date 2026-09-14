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
    ABS,
    LOG,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume matrices (begin x secid)
    raw_c = panel["close"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    brent = panel["brent"].unstack("secid")

    # Ratio to adjust raw high/low/open to split and dividend-adjusted scale
    adj_factor = c / (raw_c + 1e-12)
    adj_o = o * adj_factor
    adj_h = h * adj_factor
    adj_lo = lo * adj_factor

    # 10-bar lag corresponds to 1 full trading day (10 hourly bars) on MOEX
    pc = SHIFT(c, 10)
    po = SHIFT(adj_o, 10)
    raw_pc = SHIFT(raw_c, 10)

    # Directional price displacement over 1 day plus intraday bar move (Parent 2 mechanism)
    num = 16.0 * (c - pc + 0.5 * (c - adj_o) + (c - po))

    # Multi-path true range denominator measuring expansion without distortion
    hl_diff = ABS(adj_h - SHIFT(adj_lo, 10))
    lp_diff = ABS(adj_lo - pc)
    hp_diff = ABS(adj_h - pc)
    po_quarter = ABS(pc - po) * 0.25

    den_base = hl_diff + po_quarter + 1e-7
    den_cond1 = lp_diff + hp_diff * 0.5 + po_quarter + 1e-7
    den_cond2 = hp_diff + lp_diff * 0.5 + po_quarter + 1e-7

    cond1 = (lp_diff > hl_diff) & (lp_diff > hp_diff)
    cond2 = (hp_diff > lp_diff) & (hp_diff > hl_diff)
    den = np.where(cond1, den_cond1, np.where(cond2, den_cond2, den_base))

    # Continuous directional asymmetry ratio
    asym = (hp_diff - lp_diff) / (hp_diff + lp_diff + 1e-7)
    norm_disp = (num / den) * asym

    # Multi-horizon channel ranges using raw prices to respect chart barriers (Parent 1)
    lo_20 = TS_MIN(lo, 20)
    hi_20 = TS_MAX(h, 20)
    rsv_20 = (raw_c - lo_20) / (hi_20 - lo_20 + 1e-12)

    lo_60 = TS_MIN(lo, 60)
    hi_60 = TS_MAX(h, 60)
    rsv_60 = (raw_c - lo_60) / (hi_60 - lo_60 + 1e-12)

    lo_150 = TS_MIN(lo, 150)
    hi_150 = TS_MAX(h, 150)
    rsv_150 = (raw_c - lo_150) / (hi_150 - lo_150 + 1e-12)

    blended_rsv = 0.30 * rsv_20 + 0.45 * rsv_60 + 0.25 * rsv_150

    # Turnover volume intensity interaction
    to_baseline = TS_MEAN(turnover, 50) + 1e-12
    to_ratio = np.clip(TS_MEAN(turnover, 10) / to_baseline, 0.5, 2.0)

    # Signed turnover flow: up-moves backed by volume signal genuine accumulation
    signed_to_flow = TS_MEAN(SIGN(DELTA(c, 1)) * turnover, 10) / to_baseline
    flow_mod = np.clip(1.0 + 0.20 * np.tanh(signed_to_flow), 0.80, 1.20)

    # Normalized bar range volatility (Parkinson proxy) to avoid noise of idio_vol
    norm_range = (h - lo) / (raw_c + 1e-12)
    range_vol = TS_MEAN(norm_range, 20) + 1e-5

    # Scaled components
    disp_conviction = (norm_disp * to_ratio) / range_vol
    channel_conviction = ((blended_rsv - 0.5) * flow_mod) / range_vol

    # Systematic market beta estimation over 250 trailing bars
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    lagged_beta_mkt = SHIFT(beta_mkt, 1)

    # 10-bar idiosyncratic return residual
    mkt_ret_10 = TS_MEAN(mkt_ret, 10) * 10.0
    idio_ret_10 = (c - pc) / (pc + 1e-7) - lagged_beta_mkt.mul(mkt_ret_10, axis=0)

    # Market drift hedge: calibrated to moderate weight (0.15) to avoid overhedging alpha
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = lagged_beta_mkt.mul(mkt_drift, axis=0)

    # Brent crude oil macro factor hedge (calibrated to 0.08 weight)
    brent_ret = LOG(brent / (SHIFT(brent, 1) + 1e-12))
    beta_oil = REGBETA(ret, brent_ret, 250)
    oil_drift = TS_MEAN(brent_ret, 20)
    oil_bias = SHIFT(beta_oil, 1).mul(oil_drift, axis=0)

    # Trailing 30-bar return momentum anchor to dampen broad momentum crowding
    stock_mom = TS_MEAN(ret, 30)

    # Multi-factor composite ranking: balances displacement, channel breakout, and idiosyncratic drift
    composite_signal = (
        0.35 * RANK(disp_conviction)
        + 0.35 * RANK(channel_conviction)
        + 0.25 * RANK(idio_ret_10)
        - 0.15 * RANK(mkt_bias)
        - 0.08 * RANK(oil_bias)
        - 0.20 * RANK(stock_mom)
    )

    # 7-bar exponential moving average to achieve low churn (<165 turnover) and high stability
    return EMA(RANK(composite_signal), 7)