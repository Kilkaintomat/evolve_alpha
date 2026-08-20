from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context primitives for microstructure processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy
    # Captures liquidity frictions (spread proxy) based on high-low volatility.
    # Using log-range squared as a robust estimator of daily dispersion.
    log_range = (np.log(high / low)**2)
    spread_proxy = log_range.rolling(20).mean()
    
    # 2. Macro Tilt: USDRUB sensitivity component
    # Capture sensitivity to FX shocks to differentiate from pure momentum.
    # Using absolute correlation to detect regime-dependent latent sensitivity.
    usdrub_ret = usdrub.pct_change()
    close_ret = close.pct_change()
    macro_tilt = CORR(close_ret, usdrub_ret, 40).abs()
    
    # 3. Liquidity-Microstructure Signal
    # Signal is the inverse of the spread (liquidity premium) modulated by macro sensitivity.
    # High liquidity (low spread) and high macro sensitivity provide a distinct anomaly.
    raw_signal = (1.0 / (spread_proxy + 1e-6)) * (1.0 + macro_tilt)
    
    # 4. Temporal decay: Shortened window to 10 bars
    # Fast decay captures transient microstructure frictions more effectively than long-term trends.
    smoothed = DECAYLINEAR(raw_signal, 10)
    
    # 5. Final cross-sectional normalization
    # ZSCORE ensures stable distribution for the beta-neutral projection subspace.
    return ZSCORE(RANK(smoothed))