from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Capture overnight information (Gap) with non-linear tail amplification
    # SIGNEDPOWER amplifies extreme gap moves to signal stronger reversal potential
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_ranked = SIGNEDPOWER(RANK(gap), 2.0)
    
    # 2. Abnormal volume calculation to condition on liquidity
    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    # Use RANK instead of ZSCORE to dampen the impact of extreme price outliers
    vwap_pressure = RANK((close / (vwap + 1e-9)) - 1.0)
    
    # 4. Construct signals using 120-bar decay-weighted correlation
    # Increased decay significantly to reduce turnover penalty while keeping directional bias
    gap_signal = DECAYLINEAR(CORR(gap_ranked, RANK(abn_vol), 60), 120)
    
    # 5. Integrate components for reversal exploitation
    # Additive combination prevents multiplicative volatility blowups
    raw_factor = gap_signal - vwap_pressure
    
    # 6. Final cross-sectional normalization ensures stability
    return RANK(raw_factor)