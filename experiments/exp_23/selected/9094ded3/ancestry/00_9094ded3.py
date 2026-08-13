from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Overnight vs Intraday Gap: Signal persistent drift
    gap_alpha = (open_p / close.shift(1) - 1.0) - (close / open_p - 1.0)

    # 2. Institutional Imbalance: Rank-based pressure proxy
    price_imb = (close / (vwap + 1e-6) - 1.0) * RANK(val)

    # 3. Residual Momentum: 30-day decay to balance signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 30)

    # 4. Adaptive Liquidity Scaling: Sigmoid controlled by relative Amihud
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Parametric sigmoid gate replaces binary thresholding for turnover reduction
    liquidity_scale = 1.0 / (1.0 + np.exp(15.0 * (amihud_rel - 1.2)))

    # 5. Macro Regime Adjustment: Squared macro volatility increases robustness
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_gate = 1.0 / (1.0 + (fx_vol + oil_vol)**2)

    # 6. Signal Aggregation: Blending momentum with microstructure frictions
    raw_signal = (RANK(momentum) * liquidity_scale) - 0.2 * RANK(price_imb) + 0.15 * RANK(gap_alpha)

    # 7. Final Normalization: Apply EMA to smooth ranking churn further
    # 10-period EMA window chosen to balance responsiveness and decay
    return RANK(EMA(raw_signal * regime_gate, 10))