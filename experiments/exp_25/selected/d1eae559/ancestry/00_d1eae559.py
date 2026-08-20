from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary core market data for factor construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure pressure: direct VWAP vs Close difference captures intraday liquidity drainage
    # A positive difference indicates price is currently below VWAP, suggesting potential mean-reversion
    pressure = (vwap - c) / (c + 1e-9)

    # 2. Conviction: Volume shock relative to 60-day average reflects liquidity exhausted vs normal flow
    conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    
    # 3. Macro-Conditioning: Linear correlation with USDRUB captures FX-related risk sensitivity
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 4. Overnight Gap: captures information leak from the previous close to current open
    gap = np.log(o / (c_prev + 1e-9))
    
    # 5. Composite signal: Weighted summation prioritizes pressure and gap over secondary signals
    # Weights selected to emphasize microstructure mean-reversion and overnight momentum
    raw_signal = (0.4 * RANK(pressure)) + (0.2 * RANK(conviction)) + (0.2 * RANK(macro_tilt)) + (0.2 * RANK(gap))
    
    # 6. Persistence: 90-bar DECAYLINEAR smoothing balances turnover costs and signal responsiveness
    # Shorter window (90 vs 180) reduces decay lag while maintaining sufficient signal stability
    smoothed_alpha = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking provides a stable output for the long-only book
    return RANK(smoothed_alpha)