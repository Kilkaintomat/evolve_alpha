from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, REGBETA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic residual return isolation using 120-day beta for stability
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Non-linear VWAP directional pressure
    # SIGNEDPOWER helps isolate institutional shocks from minor drift
    vwap_pressure = SIGNEDPOWER((c / (vw + 1e-8)) - 1.0, 2.0)

    # 3. Robust Liquidity: Corwin-Schultz spread proxy (high/low ratios)
    # Captured as the log-squared ratio of daily high to low prices
    spread_proxy = np.log(np.maximum(h / (l + 1e-8), 1.0001))**2
    liquidity_friction = spread_proxy.rolling(20).mean()

    # 4. Macro-Regime Filter: Brent oil price 20-bar trend
    brent_trend = (brent - brent.shift(20)) / (brent.shift(20).abs() + 1e-8)
    regime_tilt = np.tanh(brent_trend * 5)

    # 5. Composite signal: merge microstructure pressure, friction, and residual return
    # Friction is a cost, so it acts as an inverse weight on signal conviction
    raw_signal = (vwap_pressure + resid_ret) * (1.0 / (liquidity_friction + 1e-8)) * regime_tilt

    # 6. Optimized smoothing: EMA(25) balances signal decay speed and turnover costs
    smoothed = EMA(raw_signal, 25)

    # 7. Final Output: RANK-based normalization for ordinal stability
    return RANK(smoothed)