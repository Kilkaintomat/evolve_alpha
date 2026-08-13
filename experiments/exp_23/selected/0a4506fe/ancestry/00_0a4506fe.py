from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight Gap: Capture news sentiment occurring outside trading hours
    gap = (open_price / close.shift(1)) - 1.0
    
    # 2. Microstructure: VWAP divergence (126-bar decay for trend-based mean reversion)
    vwap_div = DECAYLINEAR((close / (vwap + 1e-6)) - 1.0, 126)
    
    # 3. Residual Momentum: Idiosyncratic skill using 126-day beta for long-term consistency
    beta = REGBETA(ret, mkt, 126)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)
    
    # 4. Volatility Scaling: Use log-transformation of residual volatility to damp signal noise
    # Log-scaling prevents specific assets from dominating the factor due to low-volatility bias
    vol_of_vol = TS_STD(resid_ret, 60)
    vol_damp = 1.0 / (np.log1p(vol_of_vol) + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum, gap, and mean-reversion components
    # Weights are chosen to balance momentum persistence with gap-based news and VWAP reversion
    raw_signal = (momentum + 0.3 * gap - 0.4 * vwap_div) * vol_damp
    
    # 6. Cross-sectional ranking using ZSCORE
    # Apply final smoothing with a 5-bar decay to ensure low turnover
    smoothed_signal = DECAYLINEAR(raw_signal, 5)
    
    return ZSCORE(smoothed_signal)