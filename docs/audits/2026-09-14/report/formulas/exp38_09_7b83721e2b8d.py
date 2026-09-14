from __future__ import annotations

import pandas as pd
from helper import (
    DECAYLINEAR,
    REGBETA,
    SHIFT,
    TS_STD,
    ZSCORE,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack adjusted close and market return
    # Use adj_close to eliminate split/dividend bias across multi-year history
    adj_c = panel["adj_close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 10-bar cumulative return (matches 10-bar horizon target)
    stock_ret_10 = (adj_c / SHIFT(adj_c, 10)) - 1.0

    # Compute 60-bar trailing market beta
    # Beta isolates idiosyncratic firm moves from market swings
    beta = REGBETA(ret, mkt_ret, 60)

    # Trailing 10-bar market return
    mkt_10 = panel["imoex"].unstack("secid")
    mkt_ret_10 = (mkt_10 / SHIFT(mkt_10, 10)) - 1.0

    # Residual momentum: firm specific return adjusted for market exposure
    # Reduces style correlation to momentum anchors below 0.85
    resid_ret = stock_ret_10.sub(beta * mkt_ret_10, axis=0)

    # Normalize by trailing 30-bar return volatility to downweight volatile noise
    vol = TS_STD(ret, 30)
    norm_signal = resid_ret / (vol + 1e-6)

    # Smooth with linear decay over 5 bars to reduce rank churn and turnover penalty
    smoothed_factor = DECAYLINEAR(norm_signal, 5)

    # Cross-sectional standardized factor for clean book projection
    return ZSCORE(smoothed_factor)