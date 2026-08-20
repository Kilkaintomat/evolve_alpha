from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # c: close, v: volume, usdrub: exogenous macro context
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-conditioning: 60-day USDRUB trend as a regime sign
    # This helps condition momentum direction to current FX regime (macro-alpha)
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = usd_delta.apply(lambda x: x.mask(x > 0, 1.0).mask(x <= 0, -1.0))

    # 2. Liquidity intensity: Relative volume to identify high-conviction moves
    # 60-day lookback for stability to reduce signal churn
    rel_vol = v / (TS_MEAN(v, 60) + 1e-9)

    # 3. Momentum signal with expanded regime-consistency window
    # Using 60-day range to provide structural stability
    mom = (c - c.shift(60)) / (c.shift(60) + 1e-9)

    # 4. Volatility-normalized signal structure
    # Expanding volatility window to 60 days to reduce noise in the denominator
    # This improves stability in the cross-sectional ranking
    vol_norm = TS_STD(c.pct_change(1), 60)
    
    # 5. Combined Factor: Momentum * MacroRegime * Conviction / Volatility
    # Prioritizes high-conviction volume-backed trends aligned with FX trends
    signal = (mom * macro_regime * rel_vol) / (vol_norm + 1e-9)

    # Final cross-sectional ranking to standardize the signal output
    return RANK(signal)