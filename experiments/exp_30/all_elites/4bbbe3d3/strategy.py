from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE, DECAYLINEAR, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data structures
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. VWAP to Close Reversal: Captures liquidity-driven intraday pressure.
    # Using a 10-bar window for persistent microstructure signal.
    vwap_reversal = (v / c) - 1.0
    
    # 2. Macro Tilt: Normalize USDRUB impact to differentiate regimes.
    # Using 60-bar trend to condition the reversal signal.
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    
    # 3. Combine Reversal with Macro factor to build structural alpha.
    # Interaction term captures sensitivity of liquidity reversal to FX trends.
    alpha = vwap_reversal * fx_trend
    
    # 4. Smoothing and Normalization:
    # Apply DECAYLINEAR to reduce autocorrelation and noise-driven turnover.
    # ZSCORE improves cross-sectional rank separation for the long-only book.
    smoothed_alpha = DECAYLINEAR(alpha, 20)
    return ZSCORE(smoothed_alpha)