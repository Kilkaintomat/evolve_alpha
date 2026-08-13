from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for microstructure and gap analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Microstructure: Volume-Price Divergence
    # Measures institutional pressure; prices above VWAP indicate selling pressure
    # that may reverse, while prices below suggest potential support.
    vp_divergence = (close / (vwap + 1e-9)) - 1
    
    # 2. Intraday Intensity: Gap vs Drift Decomposition
    # Capture directional reversal potential. Using sign-intensity interaction
    # instead of direct multiplication to mitigate volatility noise.
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    directional_intensity = np.sign(overnight_gap) * np.abs(intraday_drift)
    
    # 3. Composite Signal Construction
    # Combine the microstructure divergence and directional intensity
    raw_signal = vp_divergence + directional_intensity
    
    # 4. Volatility Normalization
    # Normalize by trailing dispersion to stabilize signal quality across market regimes
    vol = TS_STD(close.pct_change(fill_method=None), 20)
    norm_signal = raw_signal / (vol + 1e-9)
    
    # 5. Temporal Smoothing
    # Increased window to 45 to reduce turnover and align with 0.9 autocorrelation target
    smoothed = EMA(norm_signal, span=45)
    
    # 6. Cross-Sectional Ranking
    # Final ranking for beta-neutral projection; rank ensures consistent distribution
    # for the long-short book components.
    return RANK(smoothed)