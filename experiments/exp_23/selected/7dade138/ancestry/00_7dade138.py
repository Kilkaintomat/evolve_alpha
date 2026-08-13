from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Improved overnight-intraday gap alpha
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Residual Momentum with Liquidity-Beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # Liquidity-beta coupling: amplify momentum in high-liquidity, low-beta names
    liq_beta_interaction = RANK(val) / (1.0 + beta.abs())
    momentum_adj = momentum * liq_beta_interaction

    # 3. Dynamic Sigmoid Liquidity Gate
    # Using 252-day trailing percentile to normalize the amihud relief
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean()
    # Dynamic thresholding based on the 252-day trailing percentile
    thresh = amihud_rel.rolling(252).quantile(0.5)
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - thresh)))

    # 4. Parkinson regime scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 5. Composite signal integration
    # Balance momentum (alpha), gap mean-reversion, and liquidity constraints
    raw_signal = (RANK(momentum_adj) * liq_gate) + (0.3 * RANK(gap_alpha))

    # 6. Final smoothing and cross-sectional ranking
    # Using a 3-bar EMA to increase responsiveness and Rank for cross-sectional robustness
    return RANK(EMA(raw_signal * regime_gate, 3))