from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread approximation
    # Uses the high/low range to estimate transaction costs; penalize high spread stocks
    hl_ratio = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = RANK(EMA(hl_ratio, 10))

    # 2. Liquidity Alpha: Amihud shock with continuous sigmoid gate
    # Replaces binary thresholding with a smoother, robust weighting
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    # Sigmoid gate: scales impact based on degree of liquidity shock
    liquidity_gate = 1.0 / (1.0 + np.exp(5 * (amihud_rel - 1.5)))

    # 3. Residual Momentum: Responsive 40-day decay
    # Captures idiosyncratic trend with higher reactivity to recent data
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = RANK(DECAYLINEAR(resid_ret, 40))

    # 4. Volatility Regime: Parkinson range ratio
    # Dampens signal during high-volatility regimes to protect book-level drawdown
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))

    # 5. Composite Signal Construction
    # Combine components with dynamic cross-sectional weights
    raw_signal = (momentum * liquidity_gate) - (0.4 * spread_proxy)
    
    # 6. Smooth for turnover control while preserving responsiveness
    # EMA 5 is more reactive than 10, improving recency-weighted ICIR
    smoothed_signal = EMA(raw_signal * regime_gate, 5)

    # 7. Final cross-sectional normalization provides robust ranking
    return ZSCORE(smoothed_signal)