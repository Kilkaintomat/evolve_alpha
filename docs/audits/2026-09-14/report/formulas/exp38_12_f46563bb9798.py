from __future__ import annotations

import numpy as np
import pandas as pd
from helper import (
    TS_MEAN,
    TS_STD,
    TS_SUM,
    REGBETA,
    SHIFT,
    RANK,
    EMA,
    SIGN,
    DELTA,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack panel into wide matrices (begin x secid)
    c = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    to = panel["turnover"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    raw_c = panel["close"].unstack("secid")

    # Estimate trailing 250-bar market beta with a 1-bar execution lag
    beta_mkt = REGBETA(ret, mkt_ret, 250)
    lagged_beta = SHIFT(beta_mkt, 1)

    # Compute idiosyncratic returns purged of systematic market moves
    idio_ret = ret.sub(lagged_beta.mul(mkt_ret, axis=0))

    # Multi-horizon idiosyncratic momentum: 10-bar (1 day) and 30-bar (3 days)
    # Matches the 10-bar forward evaluation horizon while maintaining structural trend
    idio_mom_10 = TS_MEAN(idio_ret, 10)
    idio_mom_30 = TS_MEAN(idio_ret, 30)
    idio_mom = 0.65 * idio_mom_10 + 0.35 * idio_mom_30

    # Relative turnover intensity baseline (50 bars ~ 1 week)
    to_baseline = TS_MEAN(to, 50) + 1e-12
    to_intensity = TS_MEAN(to, 10) / to_baseline

    # Signed turnover accumulation flow: price direction confirmed by traded volume
    signed_flow = TS_SUM(SIGN(DELTA(c, 1)) * to, 10) / (TS_SUM(to, 10) + 1e-12)

    # Microstructural execution quality: VWAP positioning normalized by raw close
    adj_factor = c / (raw_c + 1e-12)
    adj_vwap = vwap * adj_factor
    vwap_spread = (c - adj_vwap) / (c + 1e-12)

    # Single unified conviction signal: residual momentum amplified by volume flow
    flow_weight = np.clip(1.0 + 0.5 * np.tanh(signed_flow) + 0.2 * np.tanh(to_intensity - 1.0), 0.5, 1.8)
    conviction = idio_mom * flow_weight + 0.15 * np.tanh(vwap_spread * 100.0)

    # Single volatility normalization pass on the composite score to avoid double-penalizing volatile names
    idio_vol = TS_STD(idio_ret, 30) + 1e-6
    norm_conviction = conviction / idio_vol

    # Mitigate residual market drift cross-sectionally
    mkt_drift = TS_MEAN(mkt_ret, 20)
    mkt_bias = lagged_beta.mul(mkt_drift, axis=0)
    composite = RANK(norm_conviction) - 0.20 * RANK(mkt_bias)

    # Smooth with EMA-15 to keep lag-1 rank autocorrelation >= 0.90 and minimize B2 turnover drag
    return EMA(RANK(composite), 15)