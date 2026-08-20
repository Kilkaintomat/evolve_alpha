from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight gap with non-linear tail amplification
    # SIGNEDPOWER amplifies extreme gap moves to signal stronger reversal potential
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    gap_ranked = SIGNEDPOWER(RANK(gap), 2.0)
    
    # 2. Abnormal volume for liquidity conditioning
    # Normalizing volume against a 60-day mean reduces sensitivity to outliers
    adv60 = TS_MEAN(volume, 60)
    abn_vol = volume / (adv60 + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    # Captures transient micro-friction; deviation from VWAP as a reversal indicator
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 4. Construct signals using longer 120-bar decay-weighted windows
    # Longer decay target stability and reduce annual turnover to meet regularizer constraints
    gap_signal = DECAYLINEAR(CORR(gap_ranked, RANK(abn_vol), 60), 120)
    pressure_signal = RANK(vwap_pressure)
    
    # 5. Integrate components for reversal exploitation
    # Combining the decoupled signals into the final alpha score with fixed weights
    raw_factor = gap_signal - (0.5 * pressure_signal)
    
    # 6. Use ZSCORE normalization to amplify outlier signal strength
    # This improves conviction in individual names compared to standard RANK
    return ZSCORE(raw_factor)