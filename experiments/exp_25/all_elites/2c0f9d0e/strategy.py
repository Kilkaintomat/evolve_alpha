from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and liquidity data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Decompose into overnight gap and intraday return
    # Overnight gap captures opening friction; intraday return captures momentum/reversion
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)

    # 2. Risk-adjustment: Parkinson volatility as a proxy for intraday microstructure noise
    parkinson = np.square(np.log((h + 1e-9) / (l + 1e-9))) / (4 * np.log(2))
    
    # 3. Liquidity conviction: Rank-bounded approach to prevent volume spikes from skewing turnover
    # Using a 60-day window for mean volume to capture stable execution regimes
    avg_vol = TS_MEAN(v, 60)
    vol_conviction = RANK(v / (avg_vol + 1e-9))

    # 4. Integrate signals: Combine gap/return with volatility penalty and volume conviction
    # Applying volatility as a divisor penalizes 'lottery' moves that revert
    raw_alpha = (intraday_ret - overnight_gap) / (parkinson + 1e-9)
    
    # Final signal smoothing via cross-sectional rank of the weighted alpha
    # ZSCORE ensures stable distribution across the 50-stock cross-section
    factor = ZSCORE(RANK(raw_alpha) * vol_conviction)

    return factor