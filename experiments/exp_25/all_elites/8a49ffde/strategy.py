from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for volume, price, and macro context
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')  # Exogenous context: FX trend

    # 1. Price-Volume interplay: High-horizon decay trend
    # Use DECAYLINEAR to weight more recent information without creating a rigid cutoff
    # We correlate price changes with volume to capture liquidity-driven accumulation/distribution
    price_ret = c.pct_change(fill_method=None)
    pv_corr = DECAYLINEAR(CORR(price_ret, v, 60), 60)

    # 2. Exogenous Macro conditioning: 
    # Incorporate the 60-day trend of USDRUB to provide a regime-aware tilt
    # Divide by std to normalize the FX impact
    fx_trend = (fx / SHIFT(fx, 60)) - 1.0
    
    # 3. Combine: Multiply the liquidity-momentum signal by the FX regime factor
    # This creates an interaction between security-specific volume dynamics and macro environment
    raw_signal = pv_corr * fx_trend

    # 4. Final cross-sectional normalization
    # ZSCORE ensures that we rank securities relative to the cross-section,
    # which helps in maintaining a market-neutral posture when long-only book logic applies
    return ZSCORE(raw_signal)