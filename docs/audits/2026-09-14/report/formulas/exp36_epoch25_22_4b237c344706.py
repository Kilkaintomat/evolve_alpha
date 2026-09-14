from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Data Preparation
    # Unstacking for cross-sectional and time-series analysis
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    turn = panel["turnover"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")
    val = panel["value"].unstack("secid")
    usdrub = panel["usdrub"].unstack("secid")

    # 2. Stable Idiosyncratic Isolation
    # Using 250-bar (~25 days) beta to isolate security-specific moves
    # SHIFT(1) ensures the residual is tradable at the close
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret

    # 3. Dynamic Marginal Value Gap (REGBETA Anchor)
    # Marginal cost of turnover provides a more robust 'fair price' than simple ratios
    marginal_cost = REGBETA(val, turn, 20)
    z_value = ZSCORE(c - marginal_cost)

    # 4. Idiosyncratic Momentum and State
    # SLOPE_T captures acceleration on residuals (velocity of idiosyncratic trend)
    # RSV captures stochastic position within the weekly (80-bar) range
    z_trend = ZSCORE(SLOPE_T(res_ret, 10))
    rsv = (c - TS_MIN(lo, 80)) / (TS_MAX(h, 80) - TS_MIN(lo, 80) + 1e-12)
    z_rsv = ZSCORE(rsv - 0.5)

    # 5. Exogenous Macro Sensitivity
    # CORR with USDRUB identifies names with unique FX exposure regimes
    fx_sens = ZSCORE(CORR(res_ret, usdrub, 50))

    # 6. Tail-Risk Filter
    # Penalizing negative skewness (crash risk) to improve Sortino/Calmar
    skew_penalty = RANK(TS_SKEW(res_ret, 60))

    # 7. Non-Linear Signal Synthesis
    # Synthesis of Value (reversion), Trend (momentum), State (cycle), and FX sensitivity
    # SIGNEDPOWER(1.5) provides tail emphasis; LOG dampens extreme outliers
    raw_composite = (SIGNEDPOWER(z_trend, 1.5) + SIGNEDPOWER(z_rsv, 1.1) - SIGNEDPOWER(z_value, 1.1) + 0.5 * fx_sens - skew_penalty)
    sig_log = SIGN(raw_composite) * LOG(ABS(raw_composite) + 1.0)

    # 8. Conviction Gating
    # Validates signals using price-volume synergy over a 10-bar window
    pv_conviction = TS_CORR(ABS(res_ret), turn, 10)
    gated_signal = sig_log * (1.0 + GREATER(pv_conviction, 0))

    # 9. Volatility Normalization and Adaptive Smoothing
    # Using a 250-bar stable volatility baseline to dampen high-risk regimes
    vol_penalty = ZSCORE(TS_STD(res_ret, 250))
    dampened_signal = gated_signal / (1.5 + GREATER(vol_penalty, 0))

    # DECAYLINEAR(3) reduces lag relative to Parent 1 to better match 10-bar horizon
    return DECAYLINEAR(RANK(dampened_signal), 3)