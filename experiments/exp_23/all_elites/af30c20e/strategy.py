from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight vs Intraday Alpha: Decomposition to reduce signal noise
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Corwin-Schultz spread proxy: Better microstructure friction measure than price imbalance
    # Uses range of daily highs/lows to capture bid-ask spread proxies
    spread = (np.log(high/low)**2) / (4 * np.log(2))
    cs_friction = DECAYLINEAR(spread, 20)

    # 3. Residual Momentum with long-term decay to stabilize the signal
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Volatility Scaling: Use ZSCORE to better capture tail-risk distribution
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = ZSCORE(DECAYLINEAR(parkinson, 60))
    regime_gate = 1.0 / (1.0 + vol_proxy.clip(lower=0))

    # 5. Composite signal construction
    # Combine momentum and gap alpha, penalize by microstructure friction (cs_friction)
    raw_signal = (momentum + 0.3 * gap_alpha) / (cs_friction + 0.1)
    
    # 6. Smooth and normalize
    # Apply EMA to reduce daily noise and scale by risk regime
    smoothed_signal = EMA(raw_signal, 20) * regime_gate
    
    # 7. Final cross-sectional output
    return RANK(smoothed_signal)