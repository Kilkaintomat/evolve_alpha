from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for robust cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Extract idiosyncratic skill using 252-day beta windows to ensure stability
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-conditioning: Multiplicative regime interaction to capture non-linear sensitivity
    # Using 252-day trends to align with the core momentum horizon, reducing signal churn
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend)) * (1.0 + RANK(brent_trend))

    # 3. Microstructure: Normalized VWAP divergence for mean-reversion
    # Divergence from VWAP acts as a liquidity-sensitive anchor for idiosyncratic signals
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    micro_signal = ZSCORE(vwap_div)

    # 4. Liquidity Filter: Amihud proxy based on 252-day median to dampen noise
    # Stronger liquidity constraints reduce the inclusion of names prone to pricing errors
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(252).median()
    liq_adj = RANK(-amihud)

    # 5. Integrated Alpha Construction: Decoupling and weighting
    # Combining momentum and mean-reversion components, weighted by liquidity-adjusted reliability
    raw_signal = (momentum - 0.2 * micro_signal) * liq_adj

    # 6. Final normalization and cross-sectional ranking
    # Using RANK directly facilitates stable, long-only book management by enforcing ordinality
    return RANK(raw_signal)