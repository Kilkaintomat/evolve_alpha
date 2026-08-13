from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component extraction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Macro-conditioning: Trend-based alpha (120-day windows)
    usd_trend = (usdrub / usdrub.shift(120)) - 1.0
    brent_trend = (brent / brent.shift(120)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + RANK(brent_trend))

    # 3. Microstructure: VWAP divergence as a mean-reverting signal
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    # ZSCORE keeps the divergence magnitude consistent cross-sectionally
    micro_signal = ZSCORE(vwap_div)

    # 4. Liquidity Constraint: Amihud proxy penalizes illiquidity
    amihud = (resid_ret.abs() / (val + 1e-10)).rolling(60).median()
    liq_adj = RANK(-amihud)

    # 5. Volatility Scaling (Vol-of-Vol): Reduce signal during high-volatility regimes
    # Using rolling std to proxy regime risk
    vol_scaler = 1.0 / (ret.rolling(60).std() + 1e-6)

    # 6. Composite signal integration
    # Apply macro-momentum, micro-reversion, and liquidity-weighting
    raw_signal = (momentum - 0.5 * micro_signal) * liq_adj * vol_scaler

    # 7. Smoothing: EMA applied to reduce signal turnover (target < 100)
    # EMA window balances churn reduction with signal latency
    smoothed_signal = EMA(raw_signal, 20)

    # 8. Final normalization and ranking
    # RANK ensures cross-sectional stability necessary for long-only book simulator
    return RANK(smoothed_signal)