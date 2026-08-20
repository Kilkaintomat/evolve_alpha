from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy for liquidity friction
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Liquidity Premium: Amihud illiquidity to favor high-turnover, lower-risk names
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()

    # 3. Dynamic Alpha: Residual momentum over a 90-day window to improve recency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Regime Scaling: FX volatility tanh-damping for macroeconomic stability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 5. Composite signal integration with liquidity and volatility adjustments
    # Apply liquidity cost (liq_cost) and Amihud-derived penalties
    raw_signal = (momentum - 0.5 * liq_cost - 0.2 * spread) * regime_adj
    
    # 6. Final smoothing to reduce signal turn and cross-sectional normalization
    smoothed_signal = EMA(raw_signal, 10)
    
    # Return ZSCORE/RANK for consistent long-only book harness interface
    return RANK(ZSCORE(smoothed_signal))