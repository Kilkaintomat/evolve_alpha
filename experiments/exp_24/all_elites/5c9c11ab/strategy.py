from __future__ import annotations
import pandas as pd
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP-relative price drift to capture structural momentum
    # Using 1e-12 as stabilizer to avoid division errors
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Adaptive smoothing using 252-bar DECAYLINEAR
    # Longer window prioritizes trend stability, mitigating high turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 3. Robust volatility normalization using EMA range volatility
    # Replaced rolling mean with EMA(20) to smooth regime dampening
    range_vol = EMA(h / (l + 1e-12), 20)
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # 4. Beta-neutralization with 250-bar window for market stability
    # Standard approach to isolate idiosyncratic stock skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # 5. Cross-sectional ranking for long-only book harness
    # Ranks stocks by residual performance expectations
    return RANK(residual_alpha)