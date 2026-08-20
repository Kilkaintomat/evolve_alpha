from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Responsive Volatility: 20-bar Parkinson volatility for scaling microstructure
    # Shorter window follows liquidity regimes closer than the previous 60-bar standard
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # 2. Idiosyncratic component: Beta residual using 60d window
    # Focuses on stock-specific performance distinct from market beta
    beta = REGBETA(ret, mkt, 60)
    res_norm = ZSCORE((ret - beta.shift(1) * mkt) / vol_adj)

    # 3. Microstructure exhaustion: VWAP pressure (c-v) as a proxy for execution
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # 4. Overnight Gap: Mean-reversion component
    overnight_gap = -(o / c_prev - 1.0)

    # 5. Macro Regime Gate: Brent trend as a conditioning factor for microstructure alpha
    # Using EMA(60) to avoid noisy short-term price movements
    brent_ret = (brent / brent.shift(1)) - 1.0
    brent_trend = EMA(brent_ret, span=60)

    # Composite Alpha construction: combine components and gate with macro trend
    # ZSCORE ensures symmetry across the cross-section
    raw_signal = (res_norm + vwap_pressure + ZSCORE(overnight_gap)) * brent_trend
    
    # 6. Temporal Smoothing: Increased decay window (120) to reduce signal churn
    # Mitigates the turnover regularizer penalty by slowing down ranking updates
    smoothed = DECAYLINEAR(raw_signal, 120)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)