from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MEAN,
    TS_STD,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
    ABS,
    DELTA,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core input matrices
    raw_c = panel["close"].unstack("secid")
    c = panel["adj_close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    to = panel["turnover"].unstack("secid")

    # Ratio to adjust raw high/low/open to split and dividend-adjusted scale
    adj_factor = c / (raw_c + 1e-12)
    adj_o = o * adj_factor
    adj_h = h * adj_factor
    adj_l = l * adj_factor

    # 10-bar prior prices for evaluation-aligned horizon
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

    # Normalized directional conviction score
    raw_score = (num / den) * np.where(hp_diff > lp_diff, 1.0, 0.0)

    # Turnover conviction modulation: dampen bars with dormant liquidity
    to_baseline = TS_MEAN(to, 50) + 1e-12
    to_rel = np.clip(TS_MEAN(to, 10) / to_baseline, 0.5, 2.0)
    vol_weighted_score = raw_score * to_rel

    # Estimate systematic market beta over trailing 250 bars to isolate idiosyncratic drift
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    lagged_beta = SHIFT(beta_mkt, 1)
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = lagged_beta.mul(mkt_drift, axis=0)

    # Normalize by idiosyncratic return volatility to downweight noisy regimes
    idio_ret = ret.sub(lagged_beta.mul(mkt_ret, axis=0))
    idio_vol = TS_STD(idio_ret, 20) + 1e-6
    normalized_conviction = vol_weighted_score / idio_vol

    # Residual composite ranking
    composite = RANK(normalized_conviction) - 0.25 * RANK(mkt_bias)

    # Smooth with EMA-4 to lower annual turnover churn and boost net fitness
    return EMA(RANK(composite), 4)