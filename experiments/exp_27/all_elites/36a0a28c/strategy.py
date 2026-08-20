from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Enhanced microstructure and regime-conditioned liquidity signal.
    - Captures abnormal liquidity shocks using relative volume and liquidity friction.
    - Macro-conditioned by USDRUB trend to account for regime-specific liquidity risk.
    - Uses DECAYLINEAR for improved responsiveness compared to standard EMA.
    """
    # Unstacking inputs for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Proxy: Amihud-like liquidity measure
    # Measures cost of liquidity per unit of volume. 
    amihud = ret.abs() / (val + 1e-9)
    
    # 2. Abnormal Activity: Relative volume to capture flow intensity
    # Dividing by rolling mean to neutralize size effects and highlight outliers
    rel_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    
    # 3. Macro Conditioning: USDRUB trend (10-day lookback)
    # Captures systemic regime sensitivity as a multiplicative volatility multiplier
    usdrub_trend = (usdrub / usdrub.shift(10)) - 1
    
    # 4. Synthesized Signal: Interaction of liquidity, volume, and macro trend
    # Combined components aim to identify liquidity-stressed regimes
    raw_signal = amihud.multiply(rel_vol, axis=0).multiply(usdrub_trend, axis=0)
    
    # 5. Smoothing: Faster responsiveness using DECAYLINEAR
    # 20-day window reduces churn while keeping the signal responsive to current shocks
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 6. Normalization: Ensure factor is cross-sectionally stable for B2 projection
    # Inverting the sign (-ZSCORE) to align with positive target IC
    return -ZSCORE(RANK(smoothed))