from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, CORR, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Flow component: capture institutional participation via return-volume correlation
    ret = close.pct_change()
    flow = CORR(ret, vol, 30) 
    
    # 2. Information gap: capture overnight sentiment shift
    gap = (open_p / prev_close) - 1
    
    # 3. Macro regime gate: use FX correlation to modulate signal certainty
    fx_ret = usdrub.pct_change()
    fx_corr = CORR(ret, fx_ret, 40)
    macro_gate = 1.0 - fx_corr.abs() # Reduce signal weight when FX and stocks are highly correlated (regime stress)
    
    # 4. Volatility normalization: Parkinson range to weight by intraday friction
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = log_range.rolling(20).mean().pow(0.5)
    
    # 5. Non-linear interaction: multiply gap by flow direction and apply macro modulation
    # Interaction isolates overnight gaps validated by institutional flow direction
    raw_signal = (gap * np.sign(flow) * macro_gate) / (vol_adj + 1e-6)
    
    # 6. Temporal decay: reduced window (45) to improve responsiveness to alpha
    smoothed = DECAYLINEAR(raw_signal, 45)
    
    # Final cross-sectional normalization for the beta-neutral projection subspace
    return ZSCORE(RANK(smoothed))