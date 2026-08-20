from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, TS_MEAN, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for mechanism construction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP vs Close divergence measures execution efficiency
    # Using 60-bar EMA to smooth intraday price-volume friction signal
    vwap_divergence = (c / (vw + 1e-9)) - 1.0
    
    # 2. Liquidity: Abnormal scale of volume shocks relative to 60-bar mean
    # Captures institutional turnover intensity without relying on price-momentum
    abn_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    
    # 3. Macro-Conditioning: Use the sign of 60-day USDRUB trend to modulate alpha
    # Adaptation to regime shifts reduces reliance on invariant momentum factors
    regime_tilt = SIGN(usdrub - EMA(usdrub, 60))
    
    # 4. Synthesize robust microstructure signal
    # Combine divergence and volume shock, filtered by the macro-regime tilt
    raw_alpha = (RANK(vwap_divergence) * RANK(abn_vol)) * regime_tilt
    
    # 5. Stability Gate: Use 120-bar EMA to lower turnover and stabilize rank
    # Increases signal autocorrelation to meet the target of ~0.9+ low churn
    smoothed_alpha = EMA(raw_alpha, 120)
    
    # Final cross-sectional ranking for long-only book construction
    return RANK(smoothed_alpha)