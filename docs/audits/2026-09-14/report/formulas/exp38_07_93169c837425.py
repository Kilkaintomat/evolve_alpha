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
    ABS,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack continuous returns, raw trade prices, and exogenous series across the liquid universe
    raw_c = panel["close"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")

    # Ratio to adjust raw high/low/open to split and dividend-adjusted scale
    adj_factor = c / (raw_c + 1e-12)
    adj_o = o * adj_factor
    adj_h = h * adj_factor
    adj_l = l * adj_factor

    # 10-bar prior prices for evaluation-aligned horizon (1 trading day)
    pc = SHIFT(c, 10)
    po = SHIFT(adj_o, 10)
    pl = SHIFT(adj_l, 10)

    # Numerator: directional displacement over 10 bars adjusted for intraday bar structure
    num = 16.0 * (c - pc + (c - adj_o) * 0.5 + pc - po)

    # Multi-path true-range denominator calculation
    hl_diff = ABS(adj_h - pl)
    lp_diff = ABS(adj_l - pc)
    hp_diff = ABS(adj_h - pc)
    po_quarter = ABS(pc - po) * 0.25

    den_base = hl_diff + po_quarter + 1e-7
    den_cond1 = lp_diff + hp_diff * 0.5 + po_quarter + 1e-7
    den_cond2 = hp_diff + lp_diff * 0.5 + po_quarter + 1e-7

    cond1 = (lp_diff > hl_diff) & (lp_diff > hp_diff)
    cond2 = (hp_diff > lp_diff) & (hp_diff > hl_diff)
    den = np.where(cond1, den_cond1, np.where(cond2, den_cond2, den_base))

    # Continuous directional asymmetry ratio replacing binary cutoff
    asym = (hp_diff - lp_diff) / (hp_diff + lp_diff + 1e-7)
    norm_disp = (num / den) * asym

    # Multi-horizon channel breakouts (20 bars = 2d, 60 bars = 6d, 200 bars = 20d)
    lo_20 = TS_MIN(l, 20)
    hi_20 = TS_MAX(h, 20)
    rsv_20 = (raw_c - lo_20) / (hi_20 - lo_20 + 1e-12)

    lo_60 = TS_MIN(l, 60)
    hi_60 = TS_MAX(h, 60)
    rsv_60 = (raw_c - lo_60) / (hi_60 - lo_60 + 1e-12)

    lo_200 = TS_MIN(l, 200)
    hi_200 = TS_MAX(h, 200)
    rsv_200 = (raw_c - lo_200) / (hi_200 - lo_200 + 1e-12)
    channel_score = 0.30 * rsv_20 + 0.40 * rsv_60 + 0.30 * rsv_200

    # Turnover intensity modulation: 10-bar turnover relative to trailing 50-bar baseline
    to_baseline = TS_MEAN(turnover, 50) + 1e-12
    to_rel = np.clip(TS_MEAN(turnover, 10) / to_baseline, 0.5, 2.0)

    # VWAP microstructural absorption: execution location relative to bar range
    bar_range = h - l + 1e-12
    vwap_loc = (vwap - l) / bar_range
    vwap_mult = np.clip(1.0 + 0.20 * (TS_MEAN(vwap_loc, 5) - 0.5), 0.85, 1.15)

    # Modulate displacement by liquidity and VWAP accumulation
    conviction = norm_disp * to_rel * vwap_mult

    # Beta estimation over trailing 250 bars to isolate idiosyncratic risk
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    lagged_beta = SHIFT(beta_mkt, 1)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = lagged_beta.mul(mkt_drift, axis=0)

    # Idiosyncratic return volatility scaling to downweight noisy regimes
    idio_ret = ret.sub(lagged_beta.mul(mkt_ret, axis=0))
    idio_vol = TS_STD(idio_ret, 20) + 1e-6
    scaled_conviction = conviction / idio_vol

    # Style de-correlation anchor: trailing momentum to avoid crowded beta exposure
    stock_mom = TS_MEAN(ret, 30)

    # Multi-signal cross-sectional combination
    composite = (
        0.45 * RANK(scaled_conviction)
        + 0.35 * RANK(channel_score)
        - 0.25 * RANK(mkt_bias)
        - 0.15 * RANK(stock_mom)
    )

    # Smooth with EMA-8 to enforce high rank autocorrelation (>0.92) and minimize B2 turnover penalty
    return EMA(RANK(composite), 8)