from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimator (simplified proxy)
    # Uses range of daily highs/lows to estimate intraday bid-ask spread
    hl_ratio = np.log(high / low.replace(0, 1e-8))**2
    spread = DECAYLINEAR(hl_ratio, 20)

    # 2. Residual Momentum with adaptive vol-adjustment
    # Penalizes momentum signals by the standard deviation of idiosyncratic returns
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    resid_vol = TS_STD(resid_ret, 60)
    adj_momentum = resid_ret / (resid_vol + 1e-9)
    momentum = DECAYLINEAR(adj_momentum, 180)

    # 3. Liquidity-weighted price imbalance
    # Reduces sensitivity to illiquid names by ranking by volume
    price_imbalance = (close / (panel['vwap'].unstack('secid') + 1e-6) - 1.0) * RANK(val)

    # 4. Composite signal generation
    # Balancing microstructure spread (mean-reversion) with volatility-adjusted momentum (trend)
    # Reduced coefficients for imbalance to prevent overfitting to market noise
    raw_signal = momentum - 0.1 * price_imbalance - 0.2 * RANK(spread)

    # 5. Smoothing for stability
    # EMA(10) maintains sufficient reactivity while reducing churn
    smoothed_signal = EMA(raw_signal, 10)

    # 6. Final cross-sectional normalization
    return ZSCORE(smoothed_signal)