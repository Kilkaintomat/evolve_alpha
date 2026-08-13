from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. VWAP-relative momentum: Captures structural price drift relative to trading average
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Liquidity dampener: Scale by relative volume to suppress noise in illiquid names
    # Median volume acts as a baseline to identify abnormal trading regimes
    v_med = v.rolling(60).median() + 1e-9
    liq_factor = v / v_med
    
    # 3. Volatility normalization: EMA-based range scaling for better stability than simple mean
    # Parkinson range volatility captures structural intraday shifts
    range_vol = EMA((h / (l + 1e-12)), 20)
    vol_scaled = (raw_signal * liq_factor) / (range_vol + 1e-12)
    
    # 4. Long-term smoothing: Increased window to 252 bars to target low-turnover regime
    # This reduces signal churn and improves long-term RankIC stability
    smoothed_signal = DECAYLINEAR(vol_scaled, 252)
    
    # 5. Beta-neutralization: 250-bar window for market-neutral stability
    # Removes systemic market exposure, focusing the book on idiosyncratic skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_signal - (beta.shift(1) * mkt)
    
    # Final cross-sectional rank for stable long-only construction
    return RANK(residual_alpha)