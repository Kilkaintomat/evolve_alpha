from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Rank-based macro stabilization
    # Use rank of rolling vol to dampen macro shocks without raw amplitude spikes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    oil_vol = (brent / brent.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (RANK(fx_vol) + RANK(oil_vol) + 0.1)

    # 2. Institutional Flow: VWAP divergence with turnover rank
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Path-Quality Filter: Prefer stable price paths (low vol rank)
    # TS_RANK(120) of volatility identifies names with consistent return profiles
    vol_path = TS_STD(ret, 60)
    path_quality = 1.0 - TS_RANK(vol_path, 120)

    # 4. Residual Momentum: Optimized 60-day decay to match information horizon
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)

    # 5. Composite Alpha Construction
    # Combine momentum and microstructure, scaled by regime and path quality
    raw_signal = (momentum - 0.15 * vwap_signal) * regime_adj * path_quality

    # 6. Final cross-sectional normalization
    # Use RANK to ensure the long-only book focuses on highest conviction names
    return RANK(raw_signal)