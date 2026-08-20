from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    # Using adj_close for momentum and vwap for micro-structure pressure
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence & Corwin-Schultz-like friction
    # Capture intraday mean-reversion and liquidity cost dynamics
    vwap_pressure = ZSCORE((c - vwap) / (c + 1e-9))
    hl_spread = np.log(h / (l + 1e-9))**2
    friction = RANK(hl_spread.rolling(20).mean())

    # 2. Residual Performance: Beta neutralization
    # Using dynamic DECAYLINEAR weights for beta to adapt to systemic changes
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 3. Path Quality: Volatility-regime dampener
    # Adaptive scaler for signal intensity based on trailing volatility
    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
    path_quality = range_vol_20 / (range_vol_60 + 1e-9)

    # 4. Macro Conditioning: Volatility-adjusted FX trend
    # Scaling by FX volatility ensures macro conviction
    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
    fx_vol = fx.rolling(20).std() + 1e-9
    fx_conviction = ZSCORE(fx_trend / fx_vol)

    # 5. Signal Synthesis: Combine alpha and friction factors
    # Increased responsiveness by lowering decay window to 30d
    alpha_factor = DECAYLINEAR(res_ret + 0.3 * vwap_pressure - 0.3 * friction, 30)
    
    # Apply path dampening and macro scaling
    # Dampening factor reduced to 0.3 to avoid over-suppression of valid signals
    raw_signal = alpha_factor * (1.0 - 0.3 * RANK(path_quality))
    conditioned_signal = raw_signal * (1.0 + 0.3 * fx_conviction)
    
    # Final smoothing
    smoothed = EMA(conditioned_signal, 30)

    # Final cross-sectional rank for long-only participation
    return RANK(smoothed)