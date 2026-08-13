from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Flow Proxy: Return-Volume correlation (20-day window)
    # Shortening the window to 20 days reduces correlation with crowded momentum
    flow = RANK(CORR(ret, vol, 20))

    # 2. Short-term Reversal: 3-day return reversal
    # Captures rapid mean reversion, more agile than the 5-day standard
    reversal = -RANK(TS_RANK(ret, 3))

    # 3. Macro-Conditioning: USDRUB return impact
    # Incorporating FX context to provide a macro-alpha anomaly
    macro_tilt = RANK(usdrub.pct_change(1))

    # 4. Liquidity-Gating: Relative volume rank
    # Uses vol vs 60-day median to gate the alpha components
    med_vol = vol.rolling(60).median()
    liquidity_gate = RANK(vol / (med_vol + 1e-6))

    # 5. Non-linear Composite Signal
    # Scaling components by RANK ensures uniform distribution before mixing
    # Subtracting macro_tilt allows for directional betting against currency flows
    raw_signal = (flow + reversal - macro_tilt) * liquidity_gate

    # 6. Temporal Decay: 15-bar decay to balance signal horizon vs regularizer
    # Matches the responsiveness required to hit turnover targets
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final cross-sectional ranking for beta-neutral projection
    return RANK(smoothed)